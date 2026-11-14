# Right Fit AI Assistant — System Architecture Document
**Client:** Learn Overseas  
**Target Platform:** Production Decision-Support System  
**Document Version:** 1.0.0 (Production Blueprint)

---

## 1. System Overview and Objectives

The **Right Fit AI Assistant** is an enterprise-grade decision-support platform designed for Learn Overseas counsellors and study-abroad candidates. The platform automates and standardizes the transition from initial student consultation to an approved, personalized study-abroad execution roadmap.

### Core Objectives
1. **Student Profiling**: Intake 10–15 structured data points across academic, examination, financial, career, and personal preference vectors.
2. **University & Course Matching**: Deterministic evaluation of admission rules against course-level requirements across destination countries (UK, US, Canada, Australia, Ireland, Germany, etc.).
3. **Profile Improvement Analysis**: Evidence-based gap analysis identifying actionable interventions (e.g., retaking IELTS for a 0.5 band increase, GRE thresholds) with realistic timeframes, without fabricating chances.
4. **Financial Feasibility Modeling**: Traceable calculation of total cost of attendance (tuition, living, flight, visa, health insurance) matched with family contributions, education loans, and scholarship opportunities.
5. **Counsellor Intelligence & Synthesis**: LLM-augmented risk, opportunity, strength, and weakness assessment backed strictly by retrieved course facts.
6. **Graphical Execution Roadmap**: Dynamic, milestone-driven visual timeline generated only after mandatory counsellor validation and sign-off.

---

## 2. High-Level Architectural Diagram

```mermaid
flowchart TD
    subgraph Ingestion["1. Intake & CRM Ingestion"]
        CRM[Superleap CRM Form] -->|Signed Webhook / JSON| WebhookReceiver[Webhook Processing Service]
        DirectForm[Counsellor Direct UI] -->|REST / JWT| WebhookReceiver
        WebhookReceiver --> IdempotencyCheck{Idempotent & Valid?}
        IdempotencyCheck -->|No| RejectPayload[400/409 Error Log]
        IdempotencyCheck -->|Yes| Normalizer[Data Normalisation Engine]
        Normalizer --> StudentStore[(Student Profiles DB)]
    end

    subgraph Processing["2. Hybrid Intelligence Core"]
        StudentStore --> EngineDispatcher[Analysis Orchestrator]
        
        %% Deterministic Sub-engines
        EngineDispatcher --> DetMatch[Deterministic Eligibility Engine]
        EngineDispatcher --> FinEngine[Financial Feasibility Engine]
        EngineDispatcher --> GapEngine[Profile Improvement Engine]
        
        %% Knowledge Base & RAG
        UniKB[(University & Course KB)] --> DetMatch
        UniKB --> RAGVector[(pgvector / Knowledge Index)]
        FinData[(Banking & Cost Rates)] --> FinEngine
        
        %% RAG & AI Synthesis
        DetMatch --> EvidenceAggregator[Evidence Aggregator]
        GapEngine --> EvidenceAggregator
        FinEngine --> EvidenceAggregator
        RAGVector --> ContextBuilder[RAG Context Builder]
        ContextBuilder --> EvidenceAggregator
        
        EvidenceAggregator --> LLMService[LLM Synthesis & Report Generator]
        LLMService --> GuardrailCheck{Hallucination Guardrail}
        GuardrailCheck -->|Fail| FallbackTemplate[Deterministic Report Fallback]
        GuardrailCheck -->|Pass| DraftAssessment[Draft Assessment & Recommendations]
    end

    subgraph CounsellorHITL["3. Human-in-the-Loop (Counsellor Review)"]
        DraftAssessment --> CounsellorPortal[Counsellor Review Dashboard]
        CounsellorPortal --> DecisionReview{Counsellor Action}
        DecisionReview -->|Override / Remove| EditRecommendations[Modify Recommendations + Reason Log]
        EditRecommendations --> DecisionReview
        DecisionReview -->|Approved & Signed| ConfirmedAssessment[Confirmed Study-Abroad Plan]
    end

    subgraph Execution["4. Roadmap & Export"]
        ConfirmedAssessment --> RoadmapGenerator[Dynamic Roadmap Engine]
        RoadmapGenerator --> VisualTimeline[Interactive Gantt / Timeline]
        RoadmapGenerator --> PDFService[Export PDF & Student Action Pack]
        VisualTimeline --> StudentApp[Student Portal / Read-Only View]
        PDFService --> SuperleapSync[Superleap CRM Status Sync]
    end
```

---

## 3. Subsystem Breakdown

### 3.1 CRM Integration & Webhook Ingestion Service
- **Authentication**: HMAC-SHA256 signature verification via `X-Superleap-Signature` header using a shared secret.
- **Payload Validation**: Strict Pydantic models validating all academic scores (percentages, CGPA scales, backlogs, test dates, budget figures).
- **Idempotency**: Cache check using `crm_lead_id + payload_hash` in Redis / database to prevent duplicate processing.
- **Audit Trail**: Every incoming payload is stored in `webhook_events` with raw body, headers, processing status, and timestamp.

### 3.2 University Knowledge Base & Provenance Store
- Course-level schema recording tuition fees, minimum GPA/percentage, language cutoffs, GRE/GMAT thresholds, backlog ceilings, and intake deadlines.
- **Source Provenance**: Every attribute links to a `source_url`, `last_verified_at`, and `confidence_level` (`VERIFIED_OFFICIAL`, `VERIFIED_PARTNER`, `AGGREGATED_UNVERIFIED`).
- Strict precedence: Official university portals > Consultancy aggregators (Edvoy, KC Overseas, etc.).

### 3.3 Hybrid Eligibility Engine (Deterministic + AI)
To eliminate AI hallucination in admission criteria:
- **Deterministic Layer (Code-only rule engine)**:
  - Compares student CGPA/12th/UG % against university minimums.
  - Validates language proficiency (IELTS overall and individual sub-bands: Reading, Writing, Speaking, Listening).
  - Checks backlog tolerance (e.g., maximum 5 backlogs for UK Tier 1 / Germany strict caps).
  - Evaluates financial ceiling: `total_budget >= (annual_tuition + annual_living)`.
  - Classifies courses into:
    - **Safe / Strong Match**: Student exceeds all requirements by >=5% or >=0.5 IELTS band.
    - **Moderate Match**: Student meets published minimum requirements closely.
    - **Competitive / Ambitious Match**: Student is within reach (e.g., within 3-5% or competitive ranking pool).
- **AI Synthesis Layer (LLM)**:
  - Generates contextual explanations grounded purely in the deterministic results and retrieved facts.
  - Drafts narrative strength, weakness, opportunity, and risk (SWOT) summaries.
  - Prohibits asserting "Admission is guaranteed" or "Visa is guaranteed".

### 3.4 Profile Improvement Engine
- Evaluates candidate gaps where admission failed by manageable margins.
- Categorizes gaps into:
  - **Achievable**: Retaking English test (IELTS 6.0 to 6.5), taking GRE for quantitative evaluation, acquiring relevant certifications, or securing a co-signer for an education loan.
  - **Unchangeable**: Historical 10th/12th marks or completed UG graduation CGPA.
- Produces step-by-step remediation plans with realistic completion timeframes (e.g., 4–8 weeks for IELTS preparation).

### 3.5 Financial Feasibility Engine
Calculates transparent breakdowns across 4 distinct cost categories:
1. **Academic Expenses**: Tuition fees, deposit, application fees.
2. **Living Expenses**: Housing, food, transit, mandatory health insurance (NHS surcharge for UK, OSHC for Australia, TK for Germany).
3. **Pre-Departure & Travel**: Visa charges, airfare, biometric appointment fees, relocation buffer.
4. **Financing Structure**:
   - Family contribution.
   - Bank education loans: Indicative rate bands (8.5% - 13.5%), moratorium duration (course period + 6-12 months), collateral vs. non-collateral thresholds.
   - Government and university scholarships.
   - Net funding gap calculation and required initial liquid capital before departure.

### 3.6 Counsellor Approval & Human-in-the-Loop State Machine
- AI outputs are classified as `STATUS_DRAFT_PENDING_COUNSELLOR`.
- Counsellors review each proposed course match:
  - Approve recommendation.
  - Reject / Replace recommendation (with mandatory reason log for audit).
  - Add internal counsellor notes.
- Only upon explicit counsellor confirmation does the state transition to `STATUS_APPROVED`, unlocking student roadmap generation.

### 3.7 Dynamic Graphical Roadmap Generator
- Calculates backward and forward dependencies from the target academic intake (e.g., Fall September 2027 or Spring January 2027).
- Automatically assigns clear task ownership:
  - **Counsellor Tasks**: Shortlisting confirmation, application document verification, university submission, offer tracking, visa file audit.
  - **Student Tasks**: Test date booking, SOP draft writing, transcripts collection, financial affidavit execution, biometrics appointment attendance.
- Exports to interactive SVG/HTML timeline and server-rendered PDF.

---

## 4. Security, RBAC & Indian DPDP Act Compliance

1. **Role-Based Access Control (RBAC)**:
   - `ADMIN`: Knowledge base updates, system configuration, user management.
   - `COUNSELLOR`: Student consultation, eligibility overrides, roadmap approval.
   - `STUDENT`: Read-only access to approved roadmap, recommendations, and financial summaries.
2. **Data Minimization & Encryption**:
   - Sensitive student identification encrypted at rest via AES-256 (or database column-level encryption).
   - Passwords hashed using `bcrypt` / `argon2id`.
3. **DPDP Compliance**:
   - Explicit consent tracking logged upon CRM submission.
   - Data retention and student record purge capability upon request.
4. **AI Safety & Prompt Injection Prevention**:
   - System prompts are sealed and separated from user text.
   - Input sanitization on all free-form fields to prevent prompt injections.
   - Deterministic checks prevent model hallucinations on financial and admission rules.
