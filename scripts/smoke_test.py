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
                return r.status, json.loads(r.read() or b"null")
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

s, b = client()("GET", "/api/tables")
check("unauthenticated request is rejected", s == 401, (s, b))
print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
