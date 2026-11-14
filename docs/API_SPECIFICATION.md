# Right Fit AI Assistant — API Specification
**Base URL:** `/api/v1`  
**Interactive Docs:** `http://localhost:8000/docs` (Swagger UI) / `http://localhost:8000/redoc` (ReDoc)  
**Authentication:** Bearer JWT in `Authorization` header (`Bearer <token>`)

---

## 1. Authentication & Staff RBAC (`/api/v1/auth`)

### 1.1 `POST /api/v1/auth/register`
Creates new staff or counsellor user account.
- **Request Body:**
  ```json
  {
    "email": "counsellor@learnoverseas.com",
    "password": "SecurePassword123!",
    "full_name": "Priya Sharma",
    "role": "COUNSELLOR"
  }
  ```
- **Response (201 Created):** User record without password hash.

### 1.2 `POST /api/v1/auth/login`
Authenticates credentials and returns JWT bearer token.
- **Request Body:**
  ```json
  {
    "email": "counsellor@learnoverseas.com",
    "password": "SecurePassword123!"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsIn...",
    "token_type": "bearer",
    "role": "COUNSELLOR",
    "user_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "full_name": "Priya Sharma"
  }
  ```

### 1.3 `GET /api/v1/auth/me`
Returns current authenticated user details.

---

## 2. Superleap CRM Inbound Webhook (`/api/v1/webhooks`)

### 2.1 `POST /api/v1/webhooks/superleap`
Ingests 10–15 question student consultation payload from Superleap CRM.
- **Required Headers:**
  - `X-Superleap-Signature`: `sha256=<hmac_hex_digest>`
- **Response (202 Accepted):**
  ```json
  {
    "status": "QUEUED",
    "message": "Student profile successfully ingested and queued for AI assessment.",
    "crm_lead_id": "LEAD-2027-LIVE-01",
    "student_id": "f960acc0-e9f6-49b5-98d2-837a3d8c6e75",
    "received_at": "2026-11-14T10:30:00Z",
    "idempotent_replay": false
  }
  ```

---

## 3. Student Profile Management (`/api/v1/students`)

### 3.1 `GET /api/v1/students`
Lists active candidate consultation profiles for counsellor dashboard.

### 3.2 `GET /api/v1/students/{student_id}`
Returns complete student profile (academics, examinations, preferences, financials, assessment state).

---

## 4. University Intelligence & Catalog (`/api/v1/universities`)

### 4.1 `GET /api/v1/universities?country={country}`
Lists universities and accredited courses with QS rankings, tuition fees, and admission cutoffs.

### 4.2 `POST /api/v1/universities/seed`
Populates verified course records across UK, Germany, USA, Ireland, Canada, and Australia.

---

## 5. Recommendation Engine (`/api/v1/recommendations`)

### 5.1 `POST /api/v1/recommendations/generate/{student_id}`
Runs deterministic rule matcher across all courses.
- **Response:** List of course matches categorized as:
  - `SAFE`
  - `MODERATE`
  - `COMPETITIVE`
  - `POTENTIALLY_ELIGIBLE` (with step-by-step profile improvement plan)

### 5.2 `POST /api/v1/recommendations/override`
Enables counsellor to review, approve, or adjust matching category with mandatory audit reason logging.

---

## 6. Financial Intelligence & Country Advisory (`/api/v1/financial`)

### 6.1 `GET /api/v1/financial/feasibility/{student_id}/{course_id}`
Calculates comprehensive Year 1 Cost of Attendance, living expense benchmarks, partner bank loan options, and monthly EMI.

### 6.2 `GET /api/v1/financial/intelligence/country/{country_name}`
Returns post-study work permit duration, legal working hours, and living expense benchmarks.

### 6.3 `GET /api/v1/financial/government-schemes/{student_id}`
Returns applicable Indian government education subsidy schemes (CSIS, National Overseas Scholarship, state Ambedkar Vidya Nidhi).

---

## 7. Counsellor Assessment & Reporting (`/api/v1/reports`)

### 7.1 `POST /api/v1/reports/assessment/generate/{student_id}`
Synthesizes student profile and matches into executive SWOT, risk matrix, and prioritized next steps.

### 7.2 `POST /api/v1/reports/assessment/sign-off`
Counsellor human-in-the-loop gate: formally signs off on student assessment, unlocking roadmap generation.

---

## 8. Execution Roadmap & PDF Export (`/api/v1/roadmaps`)

### 8.1 `POST /api/v1/roadmaps/generate/{student_id}`
Generates personalized 20-stage dynamic milestone roadmap aligned with target intake (requires counsellor approval).

### 8.2 `PATCH /api/v1/roadmaps/tasks/{task_id}/status`
Updates roadmap task status (`COMPLETED`, `IN_PROGRESS`, `DELAYED`, `BLOCKED`).

### 8.3 `GET /api/v1/roadmaps/export/pdf/{student_id}`
Streams official, printable Learn Overseas study abroad action plan and execution roadmap PDF.
