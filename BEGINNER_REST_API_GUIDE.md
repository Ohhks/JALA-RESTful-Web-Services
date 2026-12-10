# Beginner Step-by-Step Guide: Practicing JALA REST APIs

## How All 26 Test Scenarios Are Organized

Instead of one flat list of 26 requests, the Postman collection groups JALA's API scenarios into **4 logical folders**:

1. **Folder 1 — `01_Authentication` (`POST /api/signin`)**
   - `Login_ValidInput` (`200 OK`, extracts Bearer token automatically)
   - `Login_InvalidInput` (`401 Unauthorized`)
2. **Folder 2 — `02_Create_Users` (`POST /api/users`)**
   - Valid creation + Valid email + Valid 10-digit mobile
   - Negative validation tests (`422 Unprocessable Entity`): Invalid input, Empty `first_name`, Empty `last_name`, Invalid/blank `email`, Invalid `mobile` (not 10 digits)
3. **Folder 3 — `03_Search_And_Update_Users` (`GET /api/users` & `PUT /api/users/{id}`)**
   - Search with `?search=&page=1` and edge case `?search=&page=`
   - Update with valid payload vs empty names, invalid email, invalid mobile
4. **Folder 4 — `04_Delete_Users` (`DELETE /api/users/{id}` & `DELETE /api/users`)**
   - Delete by valid ID vs non-existent ID (`404 Not Found`)
   - Delete by 10-digit mobile vs invalid-length mobile (`422`)
   - Delete by valid email vs malformed email (`422`)

---

## Why This Repo Includes Both Live & Local Practice Modes

Shared training APIs can become noisy when hundreds of students create or delete users with common IDs like `172` or `189`. Using `03-local-practice-api-and-tests/jala_mock_server.py`:
- Every validation rule (mandatory fields, email regex, duplicate email rejection, 10-digit mobile check, Bearer authentication) runs deterministically on your own machine.
- `test_rest_api.py` proves all 26 positive and negative test cases pass with real HTTP requests over localhost.
- When you are ready, point `base_url` back to `http://trainingapi.jalaacademy.com` or run `live_smoke_check.py`!
