"""
Safe Live Smoke Check against http://trainingapi.jalaacademy.com.
Verifies login, auth rejection, pagination, and full CRUD lifecycle using ONLY
a temporary unique email address that is cleaned up at the end.
"""

from datetime import datetime
import json
import urllib.error
import urllib.request


BASE_URL = "http://trainingapi.jalaacademy.com"


def call_api(method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict | str]:
    headers = {"Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(raw)
        except json.JSONDecodeError:
            return exc.code, raw


def main() -> None:
    print(f"=== Live Smoke Check: {BASE_URL} ===")

    # 1. Valid Signin
    st_login, login_body = call_api("POST", "/api/signin", {"email": "admin@jalaacademy.com", "password": "admin123"})
    assert st_login == 200 and isinstance(login_body, dict) and login_body.get("token"), f"Login failed: {st_login} {login_body}"
    token = login_body["token"]
    print(f"[PASS] POST /api/signin valid -> {st_login}")

    # 2. Invalid Signin
    st_bad, _ = call_api("POST", "/api/signin", {"email": "admin@admin.com", "password": "admin123"})
    assert st_bad == 401, f"Expected 401, got {st_bad}"
    print(f"[PASS] POST /api/signin invalid -> {st_bad}")

    # 3. Unauthenticated GET blocked
    st_unauth, _ = call_api("GET", "/api/users?search=&page=1")
    assert st_unauth == 401, f"Expected 401, got {st_unauth}"
    print(f"[PASS] GET /api/users without token -> {st_unauth}")

    # 4. Paginated GET
    st_get, get_body = call_api("GET", "/api/users?search=&page=1", token=token)
    assert st_get == 200 and isinstance(get_body, dict) and isinstance(get_body.get("data"), list)
    print(f"[PASS] GET /api/users?search=&page=1 -> {st_get} (total={get_body.get('total')})")

    # 5. Temporary user CRUD lifecycle (create -> search -> update -> delete)
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    temp_email = f"jala_smoke_{stamp}@example.com"
    temp_mobile = "9" + stamp[-9:]
    temp_payload = {
        "first_name": "Smoke",
        "last_name": "Tester",
        "email": temp_email,
        "mobile": temp_mobile,
        "dob": "1995-03-06",
        "gender": "male",
        "address": "Smoke address",
        "country": "india",
        "skills": ["aws", "fullstack"],
    }

    st_create, create_body = call_api("POST", "/api/users", temp_payload, token=token)
    assert st_create in (200, 201), f"Create failed: {st_create} {create_body}"
    print(f"[PASS] POST /api/users temporary user -> {st_create}")

    st_find, find_body = call_api("GET", f"/api/users?search={temp_email}&page=1", token=token)
    matches = find_body.get("data", []) if isinstance(find_body, dict) else []
    created_id = matches[0]["id"] if matches else None
    assert created_id is not None, f"Could not find created user {temp_email} in search: {find_body}"
    print(f"[PASS] GET search found created_id={created_id}")

    try:
        temp_payload["first_name"] = "SmokeUpdated"
        st_put, _ = call_api("PUT", f"/api/users/{created_id}", temp_payload, token=token)
        assert st_put == 200, f"Update failed: {st_put}"
        print(f"[PASS] PUT /api/users/{created_id} -> {st_put}")
    finally:
        st_del, _ = call_api("DELETE", f"/api/users/{created_id}", token=token)
        assert st_del == 200, f"Cleanup DELETE failed: {st_del}"
        print(f"[PASS] DELETE /api/users/{created_id} cleanup -> {st_del}")


if __name__ == "__main__":
    main()
