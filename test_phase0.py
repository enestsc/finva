import urllib.request
import json
import time

BASE = "http://localhost:8000"

def req(method, path, data=None, cookies=None):
    headers = {"Content-Type": "application/json"}
    if cookies:
        headers["Cookie"] = cookies
    r = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(data).encode() if data else None,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(r) as res:
            body = json.loads(res.read())
            # grab cookies
            cookie_header = res.headers.get("Set-Cookie", "")
            return res.status, body, cookie_header
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), ""

# ── 1. Register ────────────────────────────────────────────────
ts = int(time.time())
email = f"phase0_e2e_{ts}@test.com"
print(f"\n=== TEST: {email} ===\n")

status, body, _ = req("POST", "/api/auth/register", {
    "email": email,
    "password": "SecureTest_99!!",
    "full_name": "Phase0 E2E Test",
})
print(f"[1] Register → {status}")
assert status == 201, f"Expected 201, got {status}: {body}"
print(f"    user_id: {body['user']['id']}")

# ── 2. Login ───────────────────────────────────────────────────
status, body, raw_cookies = req("POST", "/api/auth/login", {
    "email": email,
    "password": "SecureTest_99!!",
})
print(f"[2] Login   → {status}")
assert status == 200, f"Expected 200, got {status}: {body}"
print(f"    message: {body['message']}")

# Parse access_token cookie
access_cookie = ""
for c in raw_cookies.split(","):
    if "access_token=" in c:
        access_cookie = c.strip().split(";")[0]
        break

# ── 3. /me ─────────────────────────────────────────────────────
status, body, _ = req("GET", "/api/auth/me", cookies=access_cookie)
print(f"[3] /me     → {status}")
assert status == 200, f"Expected 200, got {status}: {body}"
print(f"    email: {body['user']['email']}")

# ── 4. /health ─────────────────────────────────────────────────
status, body, _ = req("GET", "/health")
print(f"[4] Health  → {status}: {body}")

print("\n✅ ALL TESTS PASSED — Phase 0 backend is fully operational!\n")
