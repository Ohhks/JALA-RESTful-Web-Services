# RESTful Web Services & HTTP Guide (Beginner Reference)

This guide explains how REST APIs work using the exact **JALA Academy REST API** endpoints (`http://trainingapi.jalaacademy.com/api/...`).

---

## 1. What Is a REST API?

Think of a **REST API** (Representational State Transfer) like ordering food at a restaurant:
- **Client (Postman / Python / Browser)**: You are the customer making a request.
- **Request (HTTP Method + URL + Headers + Body)**: Your order slip.
- **Server (`trainingapi.jalaacademy.com`)**: The kitchen validating your token and data, talking to the database.
- **Response (Status Code + JSON)**: The dish (or error reason) sent back to you.

---

## 2. HTTP Methods Used in CRUD

| Operation | HTTP Method | JALA Endpoint Example | Meaning |
|---|---|---|---|
| **Login / Auth** | `POST` | `/api/signin` | Send email + password to receive a Bearer Token |
| **Create** | `POST` | `/api/users` | Create a new user record from a JSON request body |
| **Read / Search** | `GET` | `/api/users?search=&page=1` | Fetch paginated users filtered by optional query params (`GET` never has a body) |
| **Update (Full)** | `PUT` | `/api/users/{id}` | Update user fields for an existing user ID in the path |
| **Delete** | `DELETE` | `/api/users/{id}` or `/api/users` | Delete by ID in URL path, or by `{ "mobile": ... }` / `{ "email": ... }` in JSON body |

---

## 3. Request Anatomy: Path vs Query vs Headers vs Body

```text
POST http://trainingapi.jalaacademy.com/api/users/189
│    └────────────── Host ──────────────┘ └─── Path ───┘
│
Headers:
  Accept: application/json          <-- Tells server we expect JSON responses
  Content-Type: application/json    <-- Tells server our request body is JSON
  Authorization: Bearer 3085|UuCX...<-- Proves who we are (token from /api/signin)
```

- **Path Parameter (`/api/users/189`)**: Identifies a **specific resource** (User `#189`).
- **Query Parameter (`?search=test&page=1`)**: Filters or paginates a collection without changing the resource URL.
- **Request Body (`{ "first_name": "Test", ... }`)**: Carries structured JSON payload for `POST`, `PUT`, and `DELETE` by email/mobile.

---

## 4. Bearer Token Authentication Flow

1. Send `POST /api/signin` with `{"email": "admin@jalaacademy.com", "password": "admin123"}`.
2. Receive `200 OK` with `{"message": "Login is successfully.", "status": true, "token": "<token>"}`.
3. Attach `Authorization: Bearer <token>` on every `/api/users` request.
4. Missing or invalid token returns **`401 Unauthorized`** (`{"message": "Unauthenticated."}`).

---

## 5. HTTP Status Codes You Will See

| Code | Name | When It Happens in JALA API |
|---|---|---|
| `200` | OK | Login succeeded, search returned paginated list, update/delete succeeded |
| `201` | Created | New user created successfully |
| `400` | Bad Request | Malformed JSON syntax in request body |
| `401` | Unauthorized | Wrong login credentials (`401`) or missing/invalid Bearer token |
| `404` | Not Found | Deleting/updating a user ID, mobile, or email that does not exist |
| `422` | Unprocessable Entity | Validation failure (empty `first_name`/`last_name`, invalid email, mobile not 10 digits, duplicate email) |
