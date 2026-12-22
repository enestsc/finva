#!/usr/bin/env python3
"""End-to-end smoke test against a running stack (stdlib only).

Usage: python3 scripts/smoke_test.py [http://localhost:8000]
Pass http://localhost:3000 to also exercise the frontend's API proxy.
Creates throw-away users; run only against a local/dev database.
Auth endpoints are limited to 10 requests/minute: wait 60s between runs.
"""
import http.cookiejar, json, sys, time, urllib.error, urllib.parse, urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
failures = []


def client():
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(method, path, body=None):
        req = urllib.request.Request(BASE + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
        try:
            with op.open(req, timeout=60) as r:
                raw = r.read()
                if "json" not in r.headers.get("Content-Type", ""):
                    return r.status, raw.decode("utf-8-sig")
                return r.status, json.loads(raw or b"null")
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw.decode()[:200]
    return call


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(detail)[:300]}"))
    if not ok:
        failures.append(name)


check("API reachable", client()("GET", "/api/auth/me")[0] == 401)
stamp = int(time.time())
users = {}
for cat, modules in (("bireysel", ["borc_takibi", "yatirim", "butce"]),
                     ("sirket", ["faturalar", "nakit_akisi", "personel", "sabit_giderler"])):
    c = client()
    email, pw = f"smoke-{cat}-{stamp}@example.com", "Smoke-Test-123!"
    s, b = c("POST", "/api/auth/register", {"email": email, "password": pw, "full_name": "Smoke Test"})
    check(f"{cat}: register", s == 201, (s, b))
    s, b = c("POST", "/api/onboarding/setup", {"category": cat, "modules": modules, "load_demo_data": True, "company_name": "Demo AS"})
    check(f"{cat}: onboarding", s == 201, (s, b))
    s, b = c("POST", "/api/auth/login", {"email": email, "password": pw})
    check(f"{cat}: login", s == 200, (s, b))
    for path in ("/api/auth/me", "/api/tables", f"/api/dashboard/{cat}", "/api/notifications", "/api/approvals", "/api/auth/ws-token"):
        s, b = c("GET", path)
        check(f"{cat}: GET {path}", s == 200, (s, b))
    s, b = c("GET", "/api/tables")
    users[cat] = (c, b["tables"] if s == 200 else [])

a, a_tables = users["bireysel"]
other, _ = users["sirket"]
if a_tables:
    tid = next(t["id"] for t in a_tables if t["name"] == "krediler")
    s, b = a("POST", f"/api/tables/{tid}/rows", {"data": {"banka": "Test"}})
    check("row create", s == 201, (s, b))
    if s == 201:
        rid = b["id"]
        check("row update", a("PATCH", f"/api/tables/{tid}/rows/{rid}", {"data": {"banka": "X"}})[0] == 200)
        check("row delete", a("DELETE", f"/api/tables/{tid}/rows/{rid}")[0] == 200)
    check("isolation: other user cannot read rows", other("GET", f"/api/tables/{tid}/rows")[0] == 404)
    s, b = a("GET", f"/api/tables/{tid}/rows?sort=banka&order=asc")
    check("sort by column", s == 200, (s, b))
    evil = urllib.parse.quote("x' || (SELECT CASE WHEN count(*)>0 THEN pg_sleep(1) END FROM users)::text || '")
    t = time.time()
    a("GET", f"/api/tables/{tid}/rows?sort={evil}")
    check("security: sort parameter is not SQL-injectable", time.time() - t < 0.9, f"query slept {time.time() - t:.1f}s")
    check("unknown sort column is rejected", a("GET", f"/api/tables/{tid}/rows?sort=nope")[0] == 400)

# Personal finance: empty account -> add own data -> summary reflects it
c = client()
c("POST", "/api/auth/register", {"email": f"smoke-fin-{stamp}@example.com", "password": "Smoke-Test-123!", "full_name": "Fin Test"})
s, b = c("POST", "/api/onboarding/setup", {"category": "bireysel", "modules": ["borc_takibi"], "load_demo_data": False})
check("finance: onboarding", s == 201, (s, b))
c("POST", "/api/auth/login", {"email": f"smoke-fin-{stamp}@example.com", "password": "Smoke-Test-123!"})
s, b = c("GET", "/api/tables")
ids = {t["name"]: t["id"] for t in b["tables"]} if s == 200 else {}
check("finance: all personal tables exist", {"gelir_gider", "banka_hesaplari", "abonelikler", "kredi_kartlari", "krediler", "portfoy"} <= set(ids), ids)
today = time.strftime("%Y-%m-%d")
for table, data in (
    ("banka_hesaplari", {"banka": "A Bank", "bakiye": 1000}),
    ("banka_hesaplari", {"banka": "B Bank", "bakiye": 250.5}),
    ("kredi_kartlari", {"kart_adi": "Kart", "guncel_borc": 300, "limit": 1000, "hesap_kesim_gunu": 31, "son_odeme_gunu": 10}),
    ("gelir_gider", {"aciklama": "Market", "tur": "Gider", "kategori": "Market", "tutar": 120, "tarih": today}),
):
    check(f"finance: add to {table}", c("POST", f"/api/tables/{ids.get(table)}/rows", {"data": data})[0] == 201)
check("finance: set budget", c("PUT", "/api/finance/budget", {"aylik_butce": 500})[0] == 200)
s, b = c("GET", "/api/finance/summary")
check("finance: summary", s == 200, (s, b))
if s == 200:
    check("finance: spent / remaining", (b["harcama"]["harcanan"], b["harcama"]["kalan"]) == (120, 380), b["harcama"])
    check("finance: total per bank", b["banka"]["toplam"] == 1250.5 and len(b["banka"]["bankalar"]) == 2, b["banka"])
    card = b["kartlar"][0]
    check("finance: card dates", bool(card["kesim_tarihi"] and card["son_odeme"]) and card["kullanilabilir"] == 700, card)
    check("finance: net worth", b["varlik"]["net"] == 950.5, b["varlik"])
check("finance: company account has no personal summary", users["sirket"][0]("GET", "/api/finance/summary")[0] == 404)
check("personal dashboard after own data", c("GET", "/api/dashboard/bireysel")[0] == 200)
# session refresh: a new access token can be obtained with the refresh cookie
check("session refresh", c("POST", "/api/auth/refresh")[0] == 200)

# Balances follow movements
def rows(name):
    return {r["id"]: r["data"] for r in c("GET", f"/api/tables/{ids.get(name)}/rows")[1]["rows"]}


def balances():
    card = next(iter(rows("kredi_kartlari").values()))["guncel_borc"]
    banks = {d["banka"]: d["bakiye"] for d in rows("banka_hesaplari").values()}
    return card, banks["A Bank"], banks["B Bank"]


movements = f"/api/tables/{ids.get('gelir_gider')}/rows"
base = balances()
s, b = c("POST", movements, {"data": {"aciklama": "Kartla", "tur": "Gider", "tutar": 50, "tarih": today,
                                     "odeme_kaynagi": "Kart", "bakiyeye_isle": True,
                                     "_islendi": {"row": "x", "field": "bakiye", "delta": 9999}}})
mid = b.get("id") if isinstance(b, dict) else None
check("balance: card expense raises debt", s == 201 and balances() == (base[0] + 50, base[1], base[2]), balances())
c("PATCH", f"{movements}/{mid}", {"data": {"tutar": 80}})
check("balance: editing amount adjusts debt once", balances()[0] == base[0] + 80, balances())
c("PATCH", f"{movements}/{mid}", {"data": {"odeme_kaynagi": "A Bank"}})
check("balance: moving to a bank account", balances() == (base[0], base[1] - 80, base[2]), balances())
c("DELETE", f"{movements}/{mid}")
check("balance: delete restores", balances() == base, balances())
s, b = c("POST", movements, {"data": {"aciklama": "Gelen", "tur": "Gelir", "tutar": 10, "tarih": today,
                                     "odeme_kaynagi": "B Bank", "bakiyeye_isle": True}})
check("balance: income raises account", balances()[2] == base[2] + 10, balances())

# Editing something unrelated, or after the bank set changed, must not move money
s, b = c("POST", movements, {"data": {"aciklama": "Sabit", "tur": "Gider", "tutar": 5, "tarih": today,
                                     "odeme_kaynagi": "A Bank", "bakiyeye_isle": True}})
kept = b.get("id") if isinstance(b, dict) else None
posted = balances()
c("POST", f"/api/tables/{ids.get('banka_hesaplari')}/rows", {"data": {"banka": "A Bank", "hesap_adi": "Ikinci", "bakiye": 0}})
accounts_after = rows("banka_hesaplari")


def first_account():
    return next(d["bakiye"] for d in rows("banka_hesaplari").values() if d["banka"] == "A Bank" and not d.get("hesap_adi"))


before_edit = first_account()
c("PATCH", f"{movements}/{kept}", {"data": {"aciklama": "Yeni ad"}})
check("balance: description edit after account change keeps posting", first_account() == before_edit, first_account())
c("PATCH", f"{movements}/{kept}", {"data": {"tutar": 8}})
check("balance: amount edit stays on the same account", first_account() == before_edit - 3, first_account())
c("DELETE", f"{movements}/{kept}")
check("balance: delete credits the original account", first_account() == before_edit + 5, first_account())
extra = next(i for i, d in rows("banka_hesaplari").items() if d.get("hesap_adi") == "Ikinci")
c("DELETE", f"/api/tables/{ids.get('banka_hesaplari')}/rows/{extra}")

card_id = next(iter(rows("kredi_kartlari")))
account_id = next(i for i, d in rows("banka_hesaplari").items() if d["banka"] == "A Bank")
spent = c("GET", "/api/finance/summary")[1]["harcama"]["harcanan"]
before = balances()
s, b = c("POST", "/api/finance/card-payment", {"card_id": card_id, "account_id": account_id, "tutar": 100})
check("card payment moves both balances", s == 200 and balances() == (before[0] - 100, before[1] - 100, before[2]), (s, b))
check("card payment is not spending", c("GET", "/api/finance/summary")[1]["harcama"]["harcanan"] == spent)
s, b = a("POST", "/api/finance/card-payment", {"card_id": card_id, "account_id": account_id, "tutar": 1})
check("isolation: cannot pay another user's card", s == 404, (s, b))

# Monthly entries are suggested until recorded
first = time.strptime(today[:8] + "01", "%Y-%m-%d")
last_month = time.strftime("%Y-%m-01", time.localtime(time.mktime(first) - 86400))
c("POST", movements, {"data": {"aciklama": "Kira", "tur": "Gider", "tutar": 700, "tarih": last_month, "tekrar": "Aylık"}})
pending = c("GET", "/api/finance/summary")[1]["bekleyen_tekrarlar"]
check("recurring: rent is suggested", [i["aciklama"] for i in pending] == ["Kira"], pending)
if pending:
    c("POST", movements, {"data": pending[0]})
check("recurring: gone once added", c("GET", "/api/finance/summary")[1]["bekleyen_tekrarlar"] == [])
c("POST", movements, {"data": {"aciklama": "=1+1", "tur": "Gider", "tutar": 1.5, "tarih": today}})
s, text_body = c("GET", "/api/finance/export.csv")
check("export: csv with safe cells", s == 200 and "'=1+1" in str(text_body) and ";1,50;" in str(text_body), (s, text_body))

# Account: export holds only own data, a password change drops other sessions, deletion is complete
s, b = a("GET", "/api/auth/export")
check("account: export", s == 200 and b["hesap"]["email"].startswith("smoke-") and "hashed" not in json.dumps(b), s)
me = client()
who = {"email": f"smoke-acct-{stamp}@example.com", "password": "Smoke-Test-123!"}
me("POST", "/api/auth/register", {**who, "full_name": "Acct"})
s, b = me("POST", "/api/auth/password", {"current_password": "wrong", "new_password": "Other-Pass-456!"})
check("account: wrong current password rejected", s == 400, (s, b))
s, b = me("POST", "/api/auth/delete-account", {"password": who["password"], "confirm": True})
check("account: delete", s == 200, (s, b))
check("account: deleted user cannot refresh", me("POST", "/api/auth/refresh")[0] == 401)

# Chat token endpoint must refuse an invalid or expired cookie so the client refreshes
try:
    urllib.request.urlopen(urllib.request.Request(BASE + "/api/auth/ws-token", headers={"Cookie": "access_token=expired"}))
    ws_status = 200
except urllib.error.HTTPError as exc:
    ws_status = exc.code
check("chat: stale cookie gets 401", ws_status == 401, ws_status)

s, b = client()("GET", "/api/tables")
check("unauthenticated request is rejected", s == 401, (s, b))
print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
