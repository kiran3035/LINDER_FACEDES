import urllib.request
import json

base_url = "http://127.0.0.1:8000/api/v1"

print("--- 1. Testing Auth Login ---")
req = urllib.request.Request(
    f"{base_url}/auth/login", 
    data=json.dumps({"email": "admin@lindnerfacades.com", "password": "admin123!"}).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)
try:
    auth_resp = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
    token = auth_resp["access_token"]
    print(f" SUCCESS. JWT Token obtained: {token[:20]}...")
except Exception as e:
    print(f" FAIL. Auth login error: {e}")
    exit(1)

print("\n--- 2. Testing Get Sources ---")
req2 = urllib.request.Request(
    f"{base_url}/sources",
    headers={"Authorization": f"Bearer {token}"},
    method="GET"
)
try:
    res = urllib.request.urlopen(req2).read().decode("utf-8")
    sources_resp = json.loads(res)
    
    if "sources" in sources_resp:
        items = sources_resp["sources"]
        print(f" SUCCESS. Found {len(items)} sources")
    else:
        print(f" WARNING. Unexpected sources format: {sources_resp.keys()}")
except Exception as e:
    print(f" FAIL. Get Sources error: {e}")

print("\n--- 3. Testing Get Opportunities ---")
req3 = urllib.request.Request(
    f"{base_url}/opportunities",
    headers={"Authorization": f"Bearer {token}"},
    method="GET"
)
try:
    res = urllib.request.urlopen(req3).read().decode("utf-8")
    opp_resp = json.loads(res)
    
    if "opportunities" in opp_resp:
        items = opp_resp["opportunities"]
        print(f" SUCCESS. Found {len(items)} opportunities.")
    else:
        print(f" WARNING. Unexpected opportunities format: {opp_resp.keys()}")
except Exception as e:
    print(f" FAIL. Get Opportunities error: {e}")

print("\n--- E2E API Verification Complete ---")
