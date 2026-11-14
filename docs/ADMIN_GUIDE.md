# Right Fit AI Assistant — System Administration & Operations Guide

## 1. Role-Based Access Control (RBAC)
The system enforces 4 permission tiers:
1. `ADMIN`: Full system access, data catalog updates, user provisioning, system logs.
2. `COUNSELLOR`: Student consultation review, recommendation category override, formal HITL sign-off, roadmap issuance.
3. `ADVISOR`: Review student profiles, draft recommendations, view financial models.
4. `STUDENT`: Read-only access to approved roadmap, recommendations, and financial summaries.

## 2. Managing University Knowledge Base
- Official source URLs must be verified every 180 days.
- When new university agreements are signed by Learn Overseas, add courses via:
  - Direct seed script update in `backend/app/data/university_catalog.py`
  - Or through administrative API endpoint `/api/v1/universities/seed`.

## 3. Audit Trail & Compliance
- Every recommendation override and formal sign-off creates an immutable record in `audit_logs` storing:
  - `actor_id` (Counsellor ID)
  - `target_id` (Recommendation ID / Assessment ID)
  - `previous_state` & `new_state`
  - Mandatory counsellor justification reason
- Indian DPDP Act 2023 compliance:
  - Student data consent is tracked upon intake submission (`dpdp_consent`).
  - Student profile deletion requests can be fulfilled by purging corresponding foreign key relations.
