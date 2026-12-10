# JALA Academy RESTful Web Services (Category 5)

Beginner-friendly, cleanly architected workspace for **JALA Academy Assignment Category 5: RESTful Web Services** — covering HTTP/REST theory, a ready-to-import Postman Collection + Environment covering all **26 JALA test scenarios**, a **zero-dependency local practice server**, and automated Python API test suites.

---

## Repository Architecture

```text
JALA-RESTful-Web-Services/
├── 01-rest-concepts-and-http-guide/
│   └── REST_BASICS_AND_STATUS_CODES.md             # REST concepts, URI anatomy, Auth, Status Codes
├── 02-postman-collection/
│   ├── JALA_ACADEMY_REST_API.postman_collection.json   # All 26 requests organized in 4 folders + tests
│   └── JALA_Environment.postman_environment.json       # Variables ({{base_url}}, {{bearer_token}}, {{user_id}})
├── 03-local-practice-api-and-tests/
│   ├── jala_mock_server.py                         # Offline Python mock server mirroring JALA API rules
│   ├── test_rest_api.py                            # 26-case automated Python unittest suite
│   └── live_smoke_check.py                         # Safe CRUD smoke test against trainingapi.jalaacademy.com
├── BEGINNER_REST_API_GUIDE.md                      # Step-by-step Postman & Python practice walkthrough
└── README.md
```

---

## Quick Start

### 1. Run the Offline 26-Scenario Test Suite (No Internet Required)
```bash
python 03-local-practice-api-and-tests/test_rest_api.py
```

### 2. Start the Local Practice Server (For Practicing in Postman Safely)
```bash
python 03-local-practice-api-and-tests/jala_mock_server.py --port 8765
```
Then switch `base_url` in Postman to `http://127.0.0.1:8765`.

### 3. Import into Postman
1. Open Postman -> **Import** -> select both JSON files in `02-postman-collection/`.
2. Select the **JALA REST Environment** in the top-right environment dropdown.
3. Run `01_Authentication -> 01_Login_ValidInput`: its Postman Test script automatically saves `bearer_token` into your environment for all remaining requests!

### 4. Run Safe Live Smoke Test Against JALA Server
```bash
python 03-local-practice-api-and-tests/live_smoke_check.py
```
*(Only creates, updates, and deletes its own temporary timestamped test user—never touches existing shared users.)*
