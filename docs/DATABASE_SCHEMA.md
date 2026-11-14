# Right Fit AI Assistant — Database Schema Specification
**Document Version:** 1.0.0  
**Target Engine:** PostgreSQL 15+ / SQLite (Local Test Suite compatible) with `pgvector` extension

---

## 1. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS ||--o{ STUDENTS : "manages"
    USERS ||--o{ AUDIT_LOGS : "performs"
    USERS ||--o{ COUNSELLOR_ASSESSMENTS : "reviews_and_signs"

    STUDENTS ||--o| STUDENT_ACADEMICS : "has"
    STUDENTS ||--o{ STUDENT_EXAMINATIONS : "undertakes"
    STUDENTS ||--o| STUDENT_PREFERENCES : "defines"
    STUDENTS ||--o| STUDENT_FINANCIALS : "declares"
    STUDENTS ||--o{ WEBHOOK_EVENTS : "ingested_via"
    STUDENTS ||--o{ RECOMMENDATIONS : "receives"
    STUDENTS ||--o{ COUNSELLOR_ASSESSMENTS : "evaluated_in"
    STUDENTS ||--o| ROADMAPS : "guided_by"

    UNIVERSITIES ||--o{ COURSES : "offers"
    UNIVERSITIES ||--o{ SCHOLARSHIPS : "sponsors"

    COURSES ||--o{ RECOMMENDATIONS : "matched_with"
    COURSES ||--o{ SCHOLARSHIPS : "applicable_to"

    RECOMMENDATIONS ||--o{ PROFILE_IMPROVEMENTS : "requires"

    ROADMAPS ||--o{ ROADMAP_TASKS : "contains"
    ROADMAP_TASKS ||--o{ ROADMAP_TASK_DEPENDENCIES : "depends_on"
```

---

## 2. Table Specifications & Data Dictionary

### 2.1 User Management & Security (`users`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Unique identifier |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL | Staff or student email |
| `hashed_password` | VARCHAR(255) | NOT NULL | Bcrypt/Argon2 password hash |
| `full_name` | VARCHAR(150) | NOT NULL | Full name of user |
| `role` | VARCHAR(30) | NOT NULL | `ADMIN`, `COUNSELLOR`, `ADVISOR`, `STUDENT` |
| `is_active` | BOOLEAN | DEFAULT TRUE | Account state |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Timestamp |
| `updated_at` | TIMESTAMPTZ | DEFAULT NOW() | Timestamp |

### 2.2 Student Profile Core (`students`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Unique student identifier |
| `crm_lead_id` | VARCHAR(100) | UNIQUE, INDEX | Superleap CRM unique Lead/Student ID |
| `assigned_counsellor_id` | UUID | FK -> `users.id`, NULLABLE | Assigned counsellor |
| `first_name` | VARCHAR(100) | NOT NULL | Student given name |
| `last_name` | VARCHAR(100) | NOT NULL | Student family name |
| `email` | VARCHAR(255) | INDEX | Contact email |
| `phone` | VARCHAR(50) | NULLABLE | Phone with country code |
| `date_of_birth` | DATE | NULLABLE | Date of birth for age/visa assessment |
| `nationality` | VARCHAR(100) | DEFAULT 'Indian' | Nationality |
| `current_city` | VARCHAR(100) | NULLABLE | Current residence |
| `status` | VARCHAR(50) | DEFAULT 'INTAKE_RECEIVED' | `INTAKE_RECEIVED`, `ANALYZING`, `PENDING_REVIEW`, `APPROVED`, `ACTIVE_ROADMAP` |
| `consent_recorded` | BOOLEAN | DEFAULT TRUE | Indian DPDP Act consent flag |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Intake timestamp |
| `updated_at` | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

### 2.3 Student Academic Record (`student_academics`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Academic record ID |
| `student_id` | UUID | FK -> `students.id`, UNIQUE | Link to student |
| `highest_qualification` | VARCHAR(100) | NOT NULL | e.g., Bachelor of Technology, B.Com, High School |
| `completion_year` | INT | NOT NULL | Year of completion |
| `stream_specialisation` | VARCHAR(150) | NOT NULL | e.g., Computer Science, Mechanical, Finance |
| `tenth_percentage` | NUMERIC(5,2) | NULLABLE | Class 10 percentage |
| `twelfth_percentage` | NUMERIC(5,2) | NULLABLE | Class 12 percentage |
| `undergraduate_gpa` | NUMERIC(5,2) | NULLABLE | Raw CGPA / Percentage |
| `undergraduate_scale` | NUMERIC(5,2) | DEFAULT 100.0 | Max scale (e.g., 10.0, 4.0, or 100) |
| `undergraduate_percentage` | NUMERIC(5,2) | NULLABLE | Normalized percentage (0-100%) |
| `postgraduate_gpa` | NUMERIC(5,2) | NULLABLE | If postgraduate exists |
| `postgraduate_percentage` | NUMERIC(5,2) | NULLABLE | Normalized percentage |
| `active_backlogs` | INT | DEFAULT 0 | Currently pending backlogs |
| `total_backlogs_history`| INT | DEFAULT 0 | Total historical backlogs |
| `academic_gap_years` | NUMERIC(3,1) | DEFAULT 0.0 | Gap years between degrees/employment |
| `gap_explanation` | TEXT | NULLABLE | Justification for gaps (medical, work, etc.) |
| `work_experience_months`| INT | DEFAULT 0 | Relevant professional work experience in months |
| `work_experience_details`| TEXT | NULLABLE | Designations and company profiles |

### 2.4 Student Standardized Examinations (`student_examinations`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Exam record ID |
| `student_id` | UUID | FK -> `students.id` | Link to student |
| `exam_type` | VARCHAR(30) | NOT NULL | `IELTS`, `TOEFL`, `PTE`, `GRE`, `GMAT`, `SAT`, `ACT` |
| `status` | VARCHAR(30) | NOT NULL | `COMPLETED`, `BOOKED`, `NOT_ATTEMPTED`, `EXEMPTED` |
| `exam_date` | DATE | NULLABLE | Date taken or scheduled |
| `overall_score` | NUMERIC(6,2) | NULLABLE | Overall band or score |
| `score_sub_reading` | NUMERIC(5,2) | NULLABLE | Reading sectional score |
| `score_sub_writing` | NUMERIC(5,2) | NULLABLE | Writing sectional score |
| `score_sub_listening`| NUMERIC(5,2) | NULLABLE | Listening sectional score |
| `score_sub_speaking` | NUMERIC(5,2) | NULLABLE | Speaking sectional score |
| `score_sub_quant` | NUMERIC(5,2) | NULLABLE | Quant sectional score (GRE/GMAT) |
| `score_sub_verbal` | NUMERIC(5,2) | NULLABLE | Verbal sectional score (GRE/GMAT) |
| `score_sub_awa` | NUMERIC(5,2) | NULLABLE | Analytical Writing score |

### 2.5 Student Preferences (`student_preferences`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Preferences ID |
| `student_id` | UUID | FK -> `students.id`, UNIQUE | Link to student |
| `preferred_course` | VARCHAR(200) | NOT NULL | Desired course (e.g., MSc Data Science) |
| `preferred_specialisation`| VARCHAR(200)| NULLABLE | Specialisation focus |
| `career_objectives` | TEXT | NULLABLE | Long term aspirations |
| `target_intake_season` | VARCHAR(30) | NOT NULL | `FALL`, `SPRING`, `SUMMER`, `WINTER` |
| `target_intake_year` | INT | NOT NULL | e.g., 2027 |
| `preferred_countries` | JSONB | NOT NULL | Array of country codes/names `['UK', 'USA']` |
| `preferred_cities` | JSONB | DEFAULT '[]' | Preferred metro locations |
| `preferred_university_type`| VARCHAR(50)| DEFAULT 'ANY' | `PUBLIC`, `PRIVATE`, `RESEARCH_INTENSIVE`, `ANY` |
| `preferred_course_duration`| VARCHAR(50)| DEFAULT 'ANY' | `ONE_YEAR`, `TWO_YEAR`, `ANY` |
| `part_time_work_required` | BOOLEAN | DEFAULT TRUE | Plans to work part-time |
| `post_study_work_priority`| VARCHAR(30)| DEFAULT 'HIGH' | `HIGH`, `MEDIUM`, `LOW` |

### 2.6 Student Financial Declaration (`student_financials`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Financials ID |
| `student_id` | UUID | FK -> `students.id`, UNIQUE | Link to student |
| `total_family_budget_inr` | NUMERIC(12,2)| NOT NULL | Total liquid/accessible family budget in INR |
| `annual_budget_inr` | NUMERIC(12,2)| NOT NULL | Annual budget limit in INR |
| `loan_required` | BOOLEAN | DEFAULT FALSE| Requires education loan |
| `loan_amount_needed_inr` | NUMERIC(12,2)| DEFAULT 0.0 | Desired loan amount in INR |
| `loan_eligibility_status` | VARCHAR(50) | DEFAULT 'UNKNOWN'| `PRE_APPROVED`, `ELIGIBLE`, `REQUIRES_COLLATERAL`, `UNKNOWN` |
| `financial_sponsor` | VARCHAR(100) | NOT NULL | `PARENTS`, `SELF`, `FAMILY_MEMBER`, `GOVERNMENT` |
| `sponsorship_capacity_inr`| NUMERIC(12,2)| NOT NULL | Maximum verifiable sponsor capacity |
| `has_property_collateral` | BOOLEAN | DEFAULT FALSE| Collateral availability for secured loans |

### 2.7 University & Course Knowledge Base (`universities`, `courses`)
#### Table: `universities`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | University ID |
| `name` | VARCHAR(255) | UNIQUE, NOT NULL | Institution name |
| `country` | VARCHAR(100) | NOT NULL, INDEX | Country name |
| `city` | VARCHAR(100) | NOT NULL | City location |
| `qs_ranking` | INT | NULLABLE | QS World Ranking |
| `official_website` | VARCHAR(500) | NOT NULL | Official home URL |
| `public_or_private` | VARCHAR(30) | DEFAULT 'PUBLIC' | Institution governance |
| `accreditations` | JSONB | DEFAULT '[]' | Accreditations |
| `campus_setting` | VARCHAR(50) | NULLABLE | `URBAN`, `SUBURBAN`, `COLLEGE_TOWN` |

#### Table: `courses`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Course ID |
| `university_id` | UUID | FK -> `universities.id`, NOT NULL | Parent university |
| `course_name` | VARCHAR(255) | NOT NULL | Degree and program title |
| `degree_level` | VARCHAR(50) | NOT NULL | `POSTGRADUATE`, `UNDERGRADUATE`, `DIPLOMA` |
| `specialisation` | VARCHAR(200) | NULLABLE | Program concentration |
| `duration_months` | INT | NOT NULL | Course duration in months |
| `tuition_fee_currency`| VARCHAR(10) | NOT NULL | `GBP`, `USD`, `CAD`, `EUR`, `AUD` |
| `annual_tuition_fee` | NUMERIC(10,2) | NOT NULL | Annual tuition fee in local currency |
| `annual_tuition_fee_inr`| NUMERIC(12,2)| NOT NULL | Converted annual tuition in INR |
| `initial_deposit_required`| NUMERIC(10,2)| DEFAULT 0.0 | Deposit to secure CAS / I-20 |
| `min_ug_percentage` | NUMERIC(5,2) | NOT NULL | Minimum graduation percentage required |
| `min_ielts_overall` | NUMERIC(3,1) | NULLABLE | Minimum overall IELTS band |
| `min_ielts_subscore` | NUMERIC(3,1) | NULLABLE | Minimum sub-band (no band less than) |
| `min_toefl_overall` | INT | NULLABLE | Minimum TOEFL iBT score |
| `min_pte_overall` | INT | NULLABLE | Minimum PTE Academic score |
| `gre_required` | BOOLEAN | DEFAULT FALSE| Is GRE mandatory |
| `min_gre_quant` | INT | NULLABLE | Minimum Quant score if required |
| `gmat_required` | BOOLEAN | DEFAULT FALSE| Is GMAT mandatory |
| `max_backlogs_allowed` | INT | DEFAULT 10 | Strict ceiling on past backlogs |
| `max_academic_gap_years`| NUMERIC(3,1)| DEFAULT 5.0 | Permissible gap with justification |
| `work_experience_min_months`| INT | DEFAULT 0 | Mandatory work experience |
| `application_deadline_fall` | VARCHAR(50) | NULLABLE | Fall intake deadline string / date |
| `application_deadline_spring`| VARCHAR(50)| NULLABLE | Spring intake deadline string / date |
| `intake_availability` | JSONB | NOT NULL | e.g. `['FALL', 'SPRING']` |
| `source_url` | VARCHAR(500) | NOT NULL | Direct admission page URL |
| `last_verified_at` | TIMESTAMPTZ | NOT NULL | Verification timestamp |
| `confidence_level` | VARCHAR(30) | NOT NULL | `VERIFIED_OFFICIAL`, `VERIFIED_PARTNER`, `AGGREGATED` |

### 2.8 Recommendations & Profile Improvements (`recommendations`, `profile_improvements`)
#### Table: `recommendations`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Recommendation ID |
| `student_id` | UUID | FK -> `students.id`, NOT NULL | Target student |
| `course_id` | UUID | FK -> `courses.id`, NOT NULL | Target course |
| `category` | VARCHAR(50) | NOT NULL | `SAFE`, `MODERATE`, `COMPETITIVE`, `POTENTIALLY_ELIGIBLE` |
| `matching_score` | NUMERIC(5,2) | NOT NULL | Explainable score (0-100%) |
| `academic_match_status`| VARCHAR(50) | NOT NULL | `EXCEEDS`, `MEETS`, `DEFICIT` |
| `exam_match_status` | VARCHAR(50) | NOT NULL | `EXCEEDS`, `MEETS`, `DEFICIT`, `NOT_ATTEMPTED` |
| `financial_match_status`| VARCHAR(50)| NOT NULL | `FEASIBLE`, `STRETCH`, `INSUFFICIENT` |
| `eligibility_explanation`| TEXT | NOT NULL | Human-readable explanation |
| `is_counsellor_approved`| BOOLEAN | DEFAULT FALSE | Counsellor approval flag |
| `counsellor_override_reason`| TEXT | NULLABLE | Mandatory note if modified |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Generation timestamp |

#### Table: `profile_improvements`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Improvement ID |
| `recommendation_id` | UUID | FK -> `recommendations.id`, NOT NULL | Related recommendation |
| `parameter_name` | VARCHAR(100) | NOT NULL | `IELTS_SCORE`, `GRE_QUANT`, `WORK_EXPERIENCE`, `LOAN_PRE_APPROVAL` |
| `current_value` | VARCHAR(100) | NOT NULL | Student's current value |
| `required_value` | VARCHAR(100) | NOT NULL | Required cutoff |
| `gap_description` | TEXT | NOT NULL | Precise description of deficiency |
| `is_achievable` | BOOLEAN | NOT NULL | True if test/experience/funds; False if completed marks |
| `recommended_action` | TEXT | NOT NULL | Actionable intervention |
| `estimated_time_weeks` | INT | NOT NULL | Estimated time to achieve |
| `expected_outcome` | TEXT | NOT NULL | Expected profile lift |

### 2.9 Counsellor Assessments (`counsellor_assessments`)
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Assessment ID |
| `student_id` | UUID | FK -> `students.id`, UNIQUE | Evaluated student |
| `counsellor_id` | UUID | FK -> `users.id`, NULLABLE | Reviewing counsellor |
| `student_overview` | TEXT | NOT NULL | Executive student summary |
| `strengths_analysis` | JSONB | NOT NULL | Array of identified strengths |
| `weaknesses_analysis`| JSONB | NOT NULL | Array of gaps/weaknesses |
| `opportunities_analysis`| JSONB | NOT NULL | Identified opportunities |
| `risks_analysis` | JSONB | NOT NULL | Visa, financial, and academic risks |
| `counsellor_next_steps`| JSONB | NOT NULL | Actionable next steps |
| `approval_status` | VARCHAR(50) | DEFAULT 'PENDING_REVIEW' | `PENDING_REVIEW`, `APPROVED`, `REVISION_REQUESTED` |
| `counsellor_notes` | TEXT | NULLABLE | Confidential internal notes |
| `signed_off_at` | TIMESTAMPTZ | NULLABLE | Timestamp of approval |

### 2.10 Roadmaps & Tasks (`roadmaps`, `roadmap_tasks`)
#### Table: `roadmaps`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Roadmap ID |
| `student_id` | UUID | FK -> `students.id`, UNIQUE | Target student |
| `counsellor_assessment_id`| UUID | FK -> `counsellor_assessments.id` | Source assessment |
| `target_intake` | VARCHAR(50) | NOT NULL | e.g. "Fall 2027" |
| `target_departure_date`| DATE | NOT NULL | Estimated departure |
| `overall_progress_percent`| NUMERIC(5,2)| DEFAULT 0.0 | Completion percentage |
| `is_active` | BOOLEAN | DEFAULT TRUE | Active status |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Timestamp |

#### Table: `roadmap_tasks`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PRIMARY KEY | Task ID |
| `roadmap_id` | UUID | FK -> `roadmaps.id`, NOT NULL | Parent roadmap |
| `stage_name` | VARCHAR(100) | NOT NULL | e.g., "Student Profiling", "Visa Filing" |
| `task_title` | VARCHAR(255) | NOT NULL | Title of the specific task |
| `description` | TEXT | NOT NULL | Step-by-step instructions |
| `owner_type` | VARCHAR(30) | NOT NULL | `COUNSELLOR`, `STUDENT`, `SHARED` |
| `priority` | VARCHAR(20) | DEFAULT 'MEDIUM' | `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` |
| `start_date` | DATE | NOT NULL | Planned start date |
| `due_date` | DATE | NOT NULL | Strict deadline |
| `status` | VARCHAR(30) | DEFAULT 'PENDING' | `PENDING`, `IN_PROGRESS`, `COMPLETED`, `DELAYED`, `BLOCKED` |
| `required_documents` | JSONB | DEFAULT '[]' | List of required docs |
| `completed_at` | TIMESTAMPTZ | NULLABLE | Actual completion date |

### 2.11 Webhook Events & Audit Trail (`webhook_events`, `audit_logs`)
- `webhook_events`: Stores every incoming raw payload from Superleap CRM, idempotency hash, headers, verification status, and error logs.
- `audit_logs`: Immutable tracking of every recommendation override, counsellor sign-off, and status transition with actor ID, timestamp, and previous/new state diff.
