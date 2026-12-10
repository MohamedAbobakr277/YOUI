# YOUI Authentication & Session Frontend Integration Contract

This document defines the backend API contract for the frontend team integrating registration, sign-in, session persistence, logout, and protected API routes.

---

## 1. Base URL & Credentialed Requests

- **Local Development Backend:** `http://localhost:8000`
- **Allowed Frontend Origin (CORS):** Configured via `CORS_ORIGINS` (default `http://localhost:3000`) with `allow_credentials=True`.
- **Mandatory Client Setting:** Every authenticated `fetch` or `Axios` request **must** include credentials so the browser sends and stores `HttpOnly` cookies:
  - `fetch`: `credentials: "include"`
  - `Axios`: `withCredentials: true`
- **Token Storage Rule:** Do **not** store JWTs in `localStorage` or `sessionStorage`. The JWT is stored exclusively in an `HttpOnly` cookie managed by the browser.

---

## 2. Cookies & CSRF Protection

On successful `POST /auth/login`, the backend sets two cookies on `Path=/`:

| Cookie Name | `HttpOnly` | `SameSite` | `Secure` | Purpose |
| :--- | :---: | :---: | :---: | :--- |
| `youi_access_token` | `true` | `lax` | `true` in production (`false` in local HTTP dev) | Signed JWT bound to a server-side MongoDB session |
| `youi_csrf_token` | `false` | `lax` | `true` in production (`false` in local HTTP dev) | Signed, session-bound CSRF token readable by frontend JS |

### Sending the CSRF Header
Cookie-authenticated state-changing requests (`POST /auth/logout`, `POST /chat`, and any future `POST`/`PUT`/`PATCH`/`DELETE` protected routes) **require** the `X-CSRF-Token` header matching the `youi_csrf_token` cookie:

```javascript
function getCookie(name) {
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : "";
}

async function apiPost(path, body) {
  const csrfToken = getCookie("youi_csrf_token");
  const response = await fetch(`http://localhost:8000${path}`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(csrfToken ? { "X-CSRF-Token": csrfToken } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  return response;
}
```

---

## 3. Endpoints

### 3.1 Register — `POST /auth/register`
Creates a new user account. Does **not** automatically log the user in (the user proceeds to sign in explicitly).

- **Auth Required:** No
- **CSRF Required:** No
- **Request Body (`application/json`):**
  ```json
  {
    "email": "user@example.com",
    "password": "StrongPassword123"
  }
  ```
  - `email`: Valid email address; whitespace-trimmed and lowercased server-side.
  - `password`: 8–128 characters, no leading/trailing spaces, must contain at least 1 uppercase letter, 1 lowercase letter, and 1 digit.
- **Success (`201 Created`):**
  ```json
  {
    "id": "6757f9...",
    "email": "user@example.com",
    "is_active": true,
    "created_at": "2026-12-09T21:40:00Z"
  }
  ```
- **Error Responses:**
  - `409 Conflict` (`EMAIL_ALREADY_EXISTS`): Email already registered.
  - `422 Unprocessable Entity` (`VALIDATION_ERROR`): Invalid email or weak password.
  - `429 Too Many Requests` (`RATE_LIMIT_EXCEEDED`): Rate limit exceeded.
  - `503 Service Unavailable` (`DATABASE_UNAVAILABLE`): Database error.

---

### 3.2 Login — `POST /auth/login`
Authenticates credentials, creates a server-side MongoDB session, sets `youi_access_token` (`HttpOnly`) and `youi_csrf_token` cookies, and returns the user profile.

- **Auth Required:** No
- **CSRF Required:** No
- **Request Body (`application/json`):**
  ```json
  {
    "email": "user@example.com",
    "password": "StrongPassword123"
  }
  ```
- **Success (`200 OK`):**
  ```json
  {
    "id": "6757f9...",
    "email": "user@example.com",
    "is_active": true,
    "created_at": "2026-12-09T21:40:00Z"
  }
  ```
- **Error Responses:**
  - `401 Unauthorized` (`INVALID_CREDENTIALS`): Generic error for wrong email or wrong password.
  - `403 Forbidden` (`ACCOUNT_INACTIVE`): Account is deactivated.
  - `429 Too Many Requests` (`RATE_LIMIT_EXCEEDED`): Rate limit exceeded.

---

### 3.3 Current Authenticated User — `GET /auth/me`
Restores authentication state after a page reload / browser refresh using the active session cookie.

- **Auth Required:** Yes (`youi_access_token` cookie)
- **CSRF Required:** No
- **Success (`200 OK`):**
  ```json
  {
    "id": "6757f9...",
    "email": "user@example.com",
    "is_active": true,
    "created_at": "2026-12-09T21:40:00Z"
  }
  ```
- **Error Responses:**
  - `401 Unauthorized` (`AUTHENTICATION_REQUIRED` / `INVALID_SESSION`): Missing, invalid, expired, or revoked session.
  - `403 Forbidden` (`ACCOUNT_INACTIVE`): Inactive account.

---

### 3.4 Logout — `POST /auth/logout`
Revokes the active server-side session in MongoDB and clears both `youi_access_token` and `youi_csrf_token` cookies.

- **Auth Required:** Yes (`youi_access_token` cookie)
- **CSRF Required:** Yes (`X-CSRF-Token` header)
- **Request Body:** None
- **Success (`200 OK`):**
  ```json
  {
    "message": "Logged out successfully."
  }
  ```
- **Error Responses:**
  - `401 Unauthorized`: No valid session.
  - `403 Forbidden` (`CSRF_VALIDATION_FAILED`): Missing or invalid `X-CSRF-Token` header.

---

### 3.5 Protected Application Endpoints
- **`POST /chat`**: Requires valid auth cookie + `X-CSRF-Token` header. The backend derives `user_id` exclusively from the authenticated user (any client-supplied `user_id` is ignored).
- **`GET /specs/{spec_id}?format=json|pdf|md`**: Requires valid auth cookie. Returns `404 SPEC_NOT_FOUND` if the specification does not exist or belongs to another user.
- **`GET /health`**: Public health check (`{"status": "ok"}`), no auth required.

---

## 4. Standard Error Format

All error responses use a consistent JSON envelope:

```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid email or password."
  }
}
```

---

## 5. Frontend Flow Recommendations

1. **Restoring Authentication on App Load / Refresh:**
   - Call `GET /auth/me` with `credentials: "include"` when the app mounts.
   - If `200 OK`, store the returned user object in React state/context (`user`, `isAuthenticated: true`).
   - If `401 Unauthorized`, treat the visitor as unauthenticated (`user: null`, `isAuthenticated: false`).
2. **Handling `401` Responses Globally:**
   - In your shared API client wrapper, if any endpoint returns `401`, clear local user state and redirect the user to the sign-in modal/page.
3. **Protecting the Chat Page:**
   - Wrap the Chat route/view in a guard (`ProtectedRoute`) that waits for the initial `GET /auth/me` check to finish, and redirects unauthenticated users to sign-in (`FR-05`).
4. **Landing Page `AuthDialog` Note:**
   - The preview `AuthDialog` in `frontend/src/App.jsx` currently includes a `"Your name"` input during registration. When connecting it, either omit `name` from the `POST /auth/register` payload (sending `{ email, password }`) or remove that field from the registration request.
