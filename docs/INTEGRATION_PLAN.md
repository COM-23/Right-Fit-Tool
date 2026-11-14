# Right Fit AI Assistant — Integration Plan & Interface Specifications
**Document Version:** 1.0.0  
**Target Platform:** Superleap CRM & External Knowledge Ingestion

---

## 1. Superleap CRM Webhook Integration

### 1.1 Webhook Flow & Architecture
```
[Superleap CRM Form Submit]
       │
       ▼ (HTTPS POST with HMAC-SHA256)
[/api/v1/webhooks/superleap]
       │
       ├──> 1. Verify Signature (X-Superleap-Signature)
       │    └── Failure: Return 401 Unauthorized
       │
       ├──> 2. Idempotency Check (crm_lead_id + updated_at)
       │    └── Duplicate: Return 200 (Already Processed)
       │
       ├──> 3. Strict Schema Validation (Pydantic)
       │    └── Failure: Return 422 Unprocessable Entity + Log
       │
       ├──> 4. Record Ingestion in `webhook_events`
       │
       ├──> 5. Dispatch Async Processing Job
       │
       └──> Return 202 Accepted: {"status": "QUEUED", "job_id": "...", "student_id": "..."}
```

### 1.2 Webhook Security & Signature Verification
Every incoming HTTP POST request from Superleap CRM must include:
- `X-Superleap-Signature`: Hex-encoded HMAC-SHA256 signature generated using the raw request body and the shared secret `SUPERLEAP_WEBHOOK_SECRET`.
- `X-Superleap-Timestamp`: ISO 8601 timestamp (requests older than 300 seconds are rejected to prevent replay attacks).
- `X-Idempotency-Key`: Optional unique client transmission ID.

### 1.3 Superleap Inbound Payload Specification (10–15 Structured Questions)
```json
{
  "crm_lead_id": "LEAD-2026-98421",
  "counsellor_email": "priya.sharma@learnoverseas.com",
  "student": {
    "first_name": "Rohan",
    "last_name": "Verma",
    "email": "rohan.verma99@example.com",
    "phone": "+919876543210",
    "date_of_birth": "2002-05-14",
    "nationality": "Indian",
    "current_city": "Pune"
  },
  "academics": {
    "highest_qualification": "B.Tech Computer Science",
    "completion_year": 2024,
    "stream_specialisation": "Computer Science & Engineering",
    "tenth_percentage": 88.5,
    "twelfth_percentage": 82.0,
    "undergraduate_gpa": 7.8,
    "undergraduate_scale": 10.0,
    "undergraduate_percentage": 74.5,
    "active_backlogs": 0,
    "total_backlogs_history": 1,
    "academic_gap_years": 0.5,
    "gap_explanation": "Internship and certification preparation",
    "work_experience_months": 18,
    "work_experience_details": "Software Engineer at Persistent Systems"
  },
  "examinations": [
    {
      "exam_type": "IELTS",
      "status": "COMPLETED",
      "exam_date": "2026-08-10",
      "overall_score": 6.5,
      "score_sub_reading": 6.5,
      "score_sub_writing": 6.0,
      "score_sub_listening": 7.0,
      "score_sub_speaking": 6.5
    },
    {
      "exam_type": "GRE",
      "status": "NOT_ATTEMPTED"
    }
  ],
  "preferences": {
    "preferred_course": "MSc Advanced Computer Science / Data Science",
    "preferred_specialisation": "Machine Learning and AI",
    "career_objectives": "AI Engineer in European tech ecosystem",
    "target_intake_season": "FALL",
    "target_intake_year": 2027,
    "preferred_countries": ["United Kingdom", "Ireland", "Germany"],
    "preferred_cities": ["London", "Manchester", "Dublin", "Berlin"],
    "preferred_university_type": "PUBLIC",
    "preferred_course_duration": "ONE_YEAR",
    "part_time_work_required": true,
    "post_study_work_priority": "HIGH"
  },
  "financials": {
    "total_family_budget_inr": 3500000.0,
    "annual_budget_inr": 2500000.0,
    "loan_required": true,
    "loan_amount_needed_inr": 2000000.0,
    "financial_sponsor": "PARENTS",
    "sponsorship_capacity_inr": 1500000.0,
    "has_property_collateral": true
  },
  "personal_preferences": {
    "accommodation_preference": "SHARED_STUDENT_APARTMENT",
    "part_time_hours_expected_per_week": 20,
    "immigration_target": "POST_STUDY_WORK_VISA"
  },
  "dpdp_consent": {
    "consent_given": true,
    "consent_timestamp": "2026-11-14T10:30:00Z",
    "consent_version": "v1.2"
  }
}
```

---

## 2. University Knowledge Base & Provenance Store

### 2.1 Multi-Tier Source Hierarchy
1. **Tier 1 (Authoritative / Ground Truth)**: Official university admission pages, official course catalogs, official UK Home Office / US USCIS / German DAAD websites.
2. **Tier 2 (Verified Partner Feeds)**: Direct institutional APIs or signed partner agreements with Learn Overseas.
3. **Tier 3 (Supplementary Aggregators)**: Edvoy, GeeBee, KC Overseas, SI-UK, Kaiser, StudyLink. Aggregator data is flagged as `AGGREGATED` and cannot override official tuition cutoffs or admission guidelines.

### 2.2 Freshness and Verification SLA
- Every course record maintains `source_url`, `last_verified_at`, and `confidence_level`.
- Records older than 180 days are automatically marked with `STALE_FLAG` and prioritized for verification.
- In all recommendations, the exact `source_url` is passed through to the counsellor interface.

---

## 3. Financial Data & Banking Partners

### 3.1 Partner Banking Rate Cards (Deterministic Benchmark Matrix)
| Provider | Loan Type | Indicative Interest Rate | Max Loan (INR) | Collateral Required | Moratorium Period |
|---|---|---|---|---|---|
| **SBI (Global Ed-Vantage)** | Secured | 8.65% - 9.65% | 1.50 Cr | Tangible Collateral | Course + 6 mos |
| **HDFC Credila** | Unsecured / Secured | 10.50% - 12.75% | 75 Lakhs (Unsecured) / 1.5 Cr (Secured) | Optional (based on profile) | Course + 12 mos |
| **Avanse Financial** | Unsecured | 11.25% - 13.50% | 60 Lakhs | No | Course + 6 mos |
| **Prodigy Finance** | USD/GBP No-Cosigner | 11.5% - 14.5% (USD base) | Full Cost of Attendance | No | Course + 6 mos |
| **MPower Financing** | USD No-Cosigner | 12.99% - 14.99% | Up to $100,000 | No | Course + 6 mos |

### 3.2 Country-Specific Living Cost Benchmarks
- **United Kingdom**:
  - Inner London: £1,483 / month (Home Office maintenance requirement, 9 months = £13,347).
  - Outer London / Rest of UK: £1,136 / month (Home Office maintenance requirement, 9 months = £10,224).
  - NHS Healthcare Surcharge: £776 / year.
- **United States**:
  - Indicative living cost: $12,000 - $18,000 / year (varies by university I-20 estimate).
  - Health insurance: $1,800 - $3,200 / year.
- **Germany**:
  - Mandatory Sperrkonto (Blocked Account): €11,904 / year (€992 / month).
  - Mandatory Public Health Insurance (TK / AOK): ~€125 / month (€1,500 / year).
- **Canada**:
  - Mandatory GIC (Guaranteed Investment Certificate): CAD 20,635 / year.
  - Health insurance: CAD 600 - 1,000 / year.
- **Australia**:
  - Migration living cost requirement: AUD 29,710 / year.
  - Overseas Student Health Cover (OSHC): AUD 600 - 900 / year.

---

## 4. Phase-by-Phase Development Milestones

```
Phase 1: Discovery, Architecture & Core Schemas (COMPLETED)
Phase 2: Core Backend Engine, Database Models & Webhook Pipeline
Phase 3: University Knowledge Base & Deterministic Eligibility Matcher
Phase 4: Financial Feasibility, Gap Remediation & Intelligence Engines
Phase 5: AI Counsellor Reporting & RAG Evidence Synthesis
Phase 6: Dynamic Interactive Roadmap Generator & Export Services
Phase 7: Full Test Suite (30 Representative Profiles) & Production Readiness
```
