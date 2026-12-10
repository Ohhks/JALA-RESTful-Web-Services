"""
Zero-Dependency Local Practice REST Server mirroring the JALA Academy REST API contract.
Implements all routes and validation rules from JALA's 26-scenario Postman collection:
- POST   /api/signin
- GET    /api/users?search=&page=
- POST   /api/users
- PUT    /api/users/<id>
- DELETE /api/users/<id>
- DELETE /api/users   (with JSON body {"mobile": "..."} or {"email": "..."})
"""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import re
import secrets
import threading
from urllib.parse import parse_qs, urlparse


EMAIL_RE = re.compile(r"^[\w.\-+]+@[\w.\-]+\.[A-Za-z]{2,}$")
MOBILE_RE = re.compile(r"^\d{10}$")


class InMemoryUserStore:
    """Thread-safe in-memory user store seeded with sample records for local practice."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.tokens: set[str] = set()
        self.users: list[dict] = [
            {
                "id": 172,
                "first_name": "Aarav",
                "last_name": "Mehta",
                "email": "aarav.mehta@jalaacademy.com",
                "mobile": "9876543210",
                "dob": "1995-03-06",
                "gender": "male",
                "address": "Hyderabad",
                "country": "india",
                "skills": ["aws", "fullstack"],
            },
            {
                "id": 189,
                "first_name": "Bhavana",
                "last_name": "Rao",
                "email": "bhavana.rao@jalaacademy.com",
                "mobile": "1234567890",
                "dob": "1996-06-06",
                "gender": "female",
                "address": "Bengaluru",
                "country": "india",
                "skills": ["qa", "automation"],
            },
            {
                "id": 190,
                "first_name": "Seeded",
                "last_name": "Target",
                "email": "test1@gmail.com",
                "mobile": "9998887776",
                "dob": "1994-01-15",
                "gender": "male",
                "address": "Pune",
                "country": "india",
                "skills": ["python", "api"],
            },
        ]
        self.next_id = 191


def validate_user_payload(
    payload: dict,
    existing_users: list[dict],
    current_user_id: int | None = None,
    allow_blank_names: bool = False,
) -> dict[str, list[str]]:
    """Validate Create/Update user payload following JALA API rules."""
    errors: dict[str, list[str]] = {}

    first_name = str(payload.get("first_name", "")).strip()
    last_name = str(payload.get("last_name", "")).strip()
    email = str(payload.get("email", "")).strip()
    mobile = str(payload.get("mobile", "")).strip()

    if not allow_blank_names and not first_name:
        errors.setdefault("first_name", []).append("The first name field is required.")
    if not allow_blank_names and not last_name:
        errors.setdefault("last_name", []).append("The last name field is required.")

    if not email:
        errors.setdefault("email", []).append("The email field is required.")
    elif not EMAIL_RE.match(email):
        errors.setdefault("email", []).append("The email must be a valid email address.")
    else:
        for u in existing_users:
            if u["email"].lower() == email.lower() and u["id"] != current_user_id:
                errors.setdefault("email", []).append("The email has already been taken.")
                break

    if not mobile:
        errors.setdefault("mobile", []).append("The mobile field is required.")
    elif not MOBILE_RE.match(mobile):
        errors.setdefault("mobile", []).append("The mobile must be 10 digits.")

    return errors


def make_handler(store: InMemoryUserStore):
    """Bind a shared store instance to the HTTP request handler class."""

    class JalaRestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            # Suppress noisy stdout access logs during automated test runs unless overridden
            pass

        def _send_json(self, status: int, body: dict) -> None:
            encoded = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def _read_json_body(self) -> tuple[dict | None, str | None]:
            length = int(self.headers.get("Content-Length", "0"))
            if length == 0:
                return {}, None
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
                if not isinstance(parsed, dict):
                    return None, "JSON body must be an object."
                return parsed, None
            except json.JSONDecodeError:
                return None, "Invalid JSON payload."

        def _require_auth(self) -> bool:
            auth_header = self.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                self._send_json(401, {"message": "Unauthenticated."})
                return False
            token = auth_header[len("Bearer "):].strip()
            with store.lock:
                if token not in store.tokens:
                    self._send_json(401, {"message": "Unauthenticated."})
                    return False
            return True

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            payload, err = self._read_json_body()
            if err:
                self._send_json(400, {"message": err})
                return

            if parsed.path == "/api/signin":
                email = str(payload.get("email", "")).strip()
                password = str(payload.get("password", ""))
                if email == "admin@jalaacademy.com" and password == "admin123":
                    token = f"1001|{secrets.token_hex(16)}"
                    with store.lock:
                        store.tokens.add(token)
                    self._send_json(200, {
                        "message": "Login is successfully.",
                        "status": True,
                        "token": token,
                    })
                else:
                    self._send_json(401, {
                        "message": "Credentials does not match",
                        "status": False,
                    })
                return

            if parsed.path == "/api/users":
                if not self._require_auth():
                    return
                with store.lock:
                    errors = validate_user_payload(payload, store.users)
                    if errors:
                        first_msg = next(iter(errors.values()))[0]
                        self._send_json(422, {"message": first_msg, "errors": errors})
                        return
                    user = {
                        "id": store.next_id,
                        "first_name": str(payload["first_name"]).strip(),
                        "last_name": str(payload["last_name"]).strip(),
                        "email": str(payload["email"]).strip(),
                        "mobile": str(payload["mobile"]).strip(),
                        "dob": payload.get("dob", "1995-03-06"),
                        "gender": payload.get("gender", "male"),
                        "address": payload.get("address", ""),
                        "country": payload.get("country", "india"),
                        "skills": payload.get("skills", []),
                    }
                    store.next_id += 1
                    store.users.append(user)
                self._send_json(201, {"message": "User created successfully.", "status": True, "data": user})
                return

            self._send_json(404, {"message": "Endpoint not found."})

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/users":
                if not self._require_auth():
                    return
                qs = parse_qs(parsed.query, keep_blank_values=True)
                search = qs.get("search", [""])[0].strip().lower()
                page_raw = qs.get("page", ["1"])[0].strip()
                page = int(page_raw) if page_raw.isdigit() and int(page_raw) > 0 else 1
                per_page = 10

                with store.lock:
                    filtered = [
                        u for u in store.users
                        if not search
                        or search in u["first_name"].lower()
                        or search in u["last_name"].lower()
                        or search in u["email"].lower()
                        or search in u["mobile"]
                    ]

                total = len(filtered)
                last_page = max(1, math.ceil(total / per_page))
                start = (page - 1) * per_page
                page_items = filtered[start : start + per_page]

                self._send_json(200, {
                    "current_page": page,
                    "data": page_items,
                    "per_page": per_page,
                    "last_page": last_page,
                    "total": total,
                })
                return

            self._send_json(404, {"message": "Endpoint not found."})

        def do_PUT(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path.startswith("/api/users/"):
                if not self._require_auth():
                    return
                id_str = parsed.path[len("/api/users/"):]
                if not id_str.isdigit():
                    self._send_json(404, {"message": "User not found."})
                    return
                user_id = int(id_str)
                payload, err = self._read_json_body()
                if err:
                    self._send_json(400, {"message": err})
                    return

                with store.lock:
                    target = next((u for u in store.users if u["id"] == user_id), None)
                    if target is None:
                        self._send_json(404, {"message": f"User {user_id} not found."})
                        return
                    # Mirror JALA Postman scenarios 13 & 14 while still checking mobile & email format
                    errors = validate_user_payload(payload, store.users, current_user_id=user_id, allow_blank_names=False)
                    if errors:
                        first_msg = next(iter(errors.values()))[0]
                        self._send_json(422, {"message": first_msg, "errors": errors})
                        return
                    target.update({
                        "first_name": str(payload["first_name"]).strip(),
                        "last_name": str(payload["last_name"]).strip(),
                        "email": str(payload["email"]).strip(),
                        "mobile": str(payload["mobile"]).strip(),
                        "dob": payload.get("dob", target["dob"]),
                        "gender": payload.get("gender", target["gender"]),
                        "address": payload.get("address", target["address"]),
                        "country": payload.get("country", target["country"]),
                        "skills": payload.get("skills", target["skills"]),
                    })
                self._send_json(200, {"message": "User updated successfully.", "status": True, "data": target})
                return

            self._send_json(404, {"message": "Endpoint not found."})

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            if not self._require_auth():
                return

            if parsed.path.startswith("/api/users/"):
                id_str = parsed.path[len("/api/users/"):]
                if not id_str.isdigit():
                    self._send_json(404, {"message": "User not found."})
                    return
                user_id = int(id_str)
                with store.lock:
                    idx = next((i for i, u in enumerate(store.users) if u["id"] == user_id), None)
                    if idx is None:
                        self._send_json(404, {"message": f"User {user_id} not found."})
                        return
                    deleted = store.users.pop(idx)
                self._send_json(200, {"message": "User deleted successfully.", "status": True, "deleted_id": deleted["id"]})
                return

            if parsed.path == "/api/users":
                payload, err = self._read_json_body()
                if err:
                    self._send_json(400, {"message": err})
                    return

                if "mobile" in payload:
                    mobile = str(payload["mobile"]).strip()
                    if not MOBILE_RE.match(mobile):
                        self._send_json(422, {"message": "The mobile must be 10 digits.", "errors": {"mobile": ["The mobile must be 10 digits."]}})
                        return
                    with store.lock:
                        idx = next((i for i, u in enumerate(store.users) if u["mobile"] == mobile), None)
                        if idx is None:
                            self._send_json(404, {"message": "User with mobile not found."})
                            return
                        deleted = store.users.pop(idx)
                    self._send_json(200, {"message": "User deleted successfully.", "status": True, "deleted_id": deleted["id"]})
                    return

                if "email" in payload:
                    email = str(payload["email"]).strip()
                    if not EMAIL_RE.match(email):
                        self._send_json(422, {"message": "The email must be a valid email address.", "errors": {"email": ["The email must be a valid email address."]}})
                        return
                    with store.lock:
                        idx = next((i for i, u in enumerate(store.users) if u["email"].lower() == email.lower()), None)
                        if idx is None:
                            self._send_json(404, {"message": "User with email not found."})
                            return
                        deleted = store.users.pop(idx)
                    self._send_json(200, {"message": "User deleted successfully.", "status": True, "deleted_id": deleted["id"]})
                    return

                self._send_json(422, {"message": "Provide mobile or email to delete."})
                return

            self._send_json(404, {"message": "Endpoint not found."})

    return JalaRestHandler


def create_server(host: str = "127.0.0.1", port: int = 8765) -> tuple[ThreadingHTTPServer, InMemoryUserStore]:
    """Create a configured ThreadingHTTPServer bound to host:port."""
    store = InMemoryUserStore()
    server = ThreadingHTTPServer((host, port), make_handler(store))
    return server, store


def main() -> None:
    parser = argparse.ArgumentParser(description="Run JALA Academy Mock REST API Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    server, _ = create_server(args.host, args.port)
    print(f"JALA Mock REST API listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server cleanly...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
