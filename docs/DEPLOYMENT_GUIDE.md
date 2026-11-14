# Right Fit AI Assistant — Production Deployment Guide

## 1. Quick Start (Local Development)

### 1.1 Prerequisites
- Python 3.10+ (tested on Python 3.14)
- Node.js 18+ (optional for static frontend)
- Git

### 1.2 Setup Environment
```bash
# 1. Clone repository
git clone <repo-url>
cd PP

# 2. Setup virtual environment
python3 -m venv backend/.venv
source backend/.venv/bin/activate

# 3. Install dependencies
pip install -r backend/requirements.txt

# 4. Copy configuration
cp .env.example backend/.env

# 5. Run test suite (37 tests)
cd backend && pytest -v

# 6. Launch Application
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 1.3 Access Points
- **Counsellor Portal:** `http://localhost:8000/`
- **Interactive OpenAPI Documentation:** `http://localhost:8000/docs`
- **ReDoc API Reference:** `http://localhost:8000/redoc`

---

## 2. Docker Deployment

### 2.1 Single Command Launch
```bash
docker-compose up --build -d
```
This boots both the FastAPI backend container and the PostgreSQL container with `pgvector`.

---

## 3. Superleap CRM Webhook Configuration
1. Log in to **Superleap CRM Admin Console**.
2. Navigate to **Integrations > Webhooks > Add Inbound Endpoint**.
3. Set Webhook URL to: `https://your-domain.com/api/v1/webhooks/superleap`.
4. Configure Secret: Match `SUPERLEAP_WEBHOOK_SECRET` in `.env`.
5. Check events: `Lead.Created`, `Lead.ConsultationFormSubmitted`.
