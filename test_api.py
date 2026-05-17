import urllib.request
import json

data = {
    "email": "test_direct_url@test.com",
    "password": "SafeVault_123!!",
    "full_name": "Test Success User"
}

req = urllib.request.Request(
    "http://localhost:8000/api/auth/register",
    data=json.dumps(data).encode('utf-8'),
    headers={"Content-Type": "application/json"}
)

try:
    with urllib.request.urlopen(req) as response:
        print(response.getcode())
        print(response.read().decode('utf-8'))
except urllib.error.HTTPError as e:
    print(e.code)
    print(e.read().decode('utf-8'))
