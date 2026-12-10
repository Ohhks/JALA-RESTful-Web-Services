"""
Automated 26-scenario REST API test suite covering all positive & negative cases
from the JALA Academy RESTful API Postman Collection against the local practice server.
"""

import json
import threading
import unittest
import urllib.error
import urllib.request

from jala_mock_server import create_server


class TestJalaRestApiSuite(unittest.TestCase):
    """Covers Authentication (1-2), Create (3-10), Update (11-18), Search (19-20), Delete (21-26)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.server, cls.store = create_server("127.0.0.1", 0)
        port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

        status, login = cls._request("POST", "/api/signin", {"email": "admin@jalaacademy.com", "password": "admin123"})
        assert status == 200
        cls.token = login["token"]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    @classmethod
    def _request(cls, method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        if token:
            headers["Authorization"] = f"Bearer {token}"

        req = urllib.request.Request(f"{cls.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    @staticmethod
    def _user_payload(**overrides) -> dict:
        base = {
            "first_name": "Test",
            "last_name": "User",
            "email": "fresh.user@example.com",
            "mobile": "9876501234",
            "dob": "1995-03-06",
            "gender": "male",
            "address": "Test address",
            "country": "india",
            "skills": ["aws", "fullstack"],
        }
        base.update(overrides)
        return base

    def test_01_02_authentication(self) -> None:
        st_ok, body_ok = self._request("POST", "/api/signin", {"email": "admin@jalaacademy.com", "password": "admin123"})
        self.assertEqual(st_ok, 200)
        self.assertTrue(body_ok["status"])
        self.assertIn("|", body_ok["token"])

        st_bad, body_bad = self._request("POST", "/api/signin", {"email": "admin@admin.com", "password": "admin123"})
        self.assertEqual(st_bad, 401)
        self.assertFalse(body_bad["status"])

        st_unauth, _ = self._request("GET", "/api/users?search=&page=1")
        self.assertEqual(st_unauth, 401)

    def test_03_to_10_create_user_cases(self) -> None:
        # 3 & 7 & 9: Valid user creation
        st, created = self._request("POST", "/api/users", self._user_payload(email="valid.create@example.com", mobile="9111111111"), token=self.token)
        self.assertEqual(st, 201)
        self.assertEqual(created["data"]["email"], "valid.create@example.com")

        # Duplicate email rejected
        st_dup, _ = self._request("POST", "/api/users", self._user_payload(email="valid.create@example.com", mobile="9222222222"), token=self.token)
        self.assertEqual(st_dup, 422)

        # 4, 5, 6: Invalid / empty first_name or last_name
        st_empty_fn, err_fn = self._request("POST", "/api/users", self._user_payload(first_name=" ", email="e1@example.com"), token=self.token)
        self.assertEqual(st_empty_fn, 422)
        self.assertIn("first_name", err_fn["errors"])

        st_empty_ln, err_ln = self._request("POST", "/api/users", self._user_payload(last_name=" ", email="e2@example.com"), token=self.token)
        self.assertEqual(st_empty_ln, 422)
        self.assertIn("last_name", err_ln["errors"])

        # 8: Invalid / blank email
        st_bad_email, err_em = self._request("POST", "/api/users", self._user_payload(email="bad-email"), token=self.token)
        self.assertEqual(st_bad_email, 422)
        self.assertIn("email", err_em["errors"])

        # 10: Invalid mobile (not 10 digits)
        st_bad_mob, err_mob = self._request("POST", "/api/users", self._user_payload(email="e3@example.com", mobile="1234567"), token=self.token)
        self.assertEqual(st_bad_mob, 422)
        self.assertIn("mobile", err_mob["errors"])

    def test_11_to_18_update_user_cases(self) -> None:
        # 11 & 15 & 17: Valid update on seeded user 189
        st_ok, updated = self._request(
            "PUT",
            "/api/users/189",
            self._user_payload(first_name="Test 3", email="updated189@test.com", mobile="3333333333"),
            token=self.token,
        )
        self.assertEqual(st_ok, 200)
        self.assertEqual(updated["data"]["first_name"], "Test 3")

        # 12: Missing user ID returns 404
        st_404, _ = self._request("PUT", "/api/users/55", self._user_payload(email="u55@test.com"), token=self.token)
        self.assertEqual(st_404, 404)

        # 13 & 14: Empty first_name / last_name
        st_fn, _ = self._request("PUT", "/api/users/189", self._user_payload(first_name=" ", email="u189a@test.com"), token=self.token)
        self.assertEqual(st_fn, 422)
        st_ln, _ = self._request("PUT", "/api/users/189", self._user_payload(last_name="  ", email="u189b@test.com"), token=self.token)
        self.assertEqual(st_ln, 422)

        # 16: Invalid email
        st_em, _ = self._request("PUT", "/api/users/189", self._user_payload(email=" test1 "), token=self.token)
        self.assertEqual(st_em, 422)

        # 18: Invalid mobile (12 digits)
        st_mob, _ = self._request("PUT", "/api/users/189", self._user_payload(email="u189c@test.com", mobile="123456789880"), token=self.token)
        self.assertEqual(st_mob, 422)

    def test_19_20_search_users(self) -> None:
        st_p1, res_p1 = self._request("GET", "/api/users?search=&page=1", token=self.token)
        self.assertEqual(st_p1, 200)
        self.assertEqual(res_p1["current_page"], 1)
        self.assertGreaterEqual(len(res_p1["data"]), 2)

        # Blank page falls back cleanly to page 1 (matching live Laravel paginator behavior)
        st_empty, res_empty = self._request("GET", "/api/users?search=&page=", token=self.token)
        self.assertEqual(st_empty, 200)
        self.assertEqual(res_empty["current_page"], 1)

    def test_21_to_26_delete_user_cases(self) -> None:
        # 21: Delete existing ID 172
        st_del_id, _ = self._request("DELETE", "/api/users/172", token=self.token)
        self.assertEqual(st_del_id, 200)

        # 22: Delete non-existent ID 49
        st_not_found, _ = self._request("DELETE", "/api/users/49", token=self.token)
        self.assertEqual(st_not_found, 404)

        # 23 & 24: Delete by valid 10-digit vs invalid 8-digit mobile
        self._request("POST", "/api/users", self._user_payload(email="del.mob@example.com", mobile="5556667778"), token=self.token)
        st_bad_mob, _ = self._request("DELETE", "/api/users", {"mobile": "12345890"}, token=self.token)
        self.assertEqual(st_bad_mob, 422)
        st_del_mob, _ = self._request("DELETE", "/api/users", {"mobile": "5556667778"}, token=self.token)
        self.assertEqual(st_del_mob, 200)

        # 25 & 26: Delete by valid email vs invalid email
        st_bad_email, _ = self._request("DELETE", "/api/users", {"email": "testemail@"}, token=self.token)
        self.assertEqual(st_bad_email, 422)
        st_del_email, _ = self._request("DELETE", "/api/users", {"email": "test1@gmail.com"}, token=self.token)
        self.assertEqual(st_del_email, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
