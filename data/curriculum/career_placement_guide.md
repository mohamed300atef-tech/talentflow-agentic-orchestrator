# Sprints Career Placement Guidelines & Egyptian Tech Hiring Partners

## Readiness Thresholds for Employer Referrals
To protect Sprints' reputation with hiring partners in Cairo and Smart Village, learners must meet strict database-verified criteria before automatic referral recommendation:
- **Ready for Placement**: `completed_modules >= 12`, `python_assignment_score >= 85`, and `readiness_status == "Ready for Placement"`.
- **In Progress**: Learner is actively progressing; eligible for mock interviews and resume prep, not yet for final employer submission without human advisor override.
- **Needs Review**: Learner has `python_assignment_score < 65` or low module completion; requires targeted mentoring and human review.
- **Dropped**: Inactive learner; cannot be referred to hiring partners.

## Key Egyptian Hiring Partners & Salary Bands (EGP / Month)
1. **Fawry** (Fintech — Smart Village / Maadi):
   - Tracks: `Advanced Agentic AI`, `Backend`, `Data Science`, `Frontend`
   - Minimum Python Score: `85`
   - Salary Band: `18,000 – 45,000 EGP`
   - Focus: Scalable payment APIs, fraud detection agents, LLM customer support automation.
2. **e& Egypt (Etisalat)** (Telecom & AI — Smart Village / New Cairo):
   - Tracks: `Advanced Agentic AI`, `Backend`, `Data Science`, `Frontend`
   - Minimum Python Score: `85`
   - Salary Band: `20,000 – 45,000 EGP`
   - Focus: Enterprise AI orchestration, telecom analytics, cloud-native microservices.
3. **Swvl** (Mobility Tech — Cairo):
   - Tracks: `Advanced Agentic AI`, `Frontend`, `Data Science`
   - Minimum Python Score: `82`
   - Salary Band: `14,000 – 40,000 EGP`
   - Focus: Route optimization ML, React/TypeScript web platforms, agentic operations.
4. **Vodafone Egypt (VOIS)** (Telecom & Global Delivery — Smart Village):
   - Tracks: `Backend`, `Data Science`, `Frontend`, `Advanced Agentic AI`
   - Minimum Python Score: `80`
   - Salary Band: `15,000 – 35,000 EGP`
   - Focus: International digital engineering, data pipelines, full-stack enterprise apps.

## Zero-Hallucination & HITL Policy
- The Career Matcher Agent MUST NEVER invent learner scores, completed modules, or employer openings.
- All learner metrics must be queried live from `sprints_learner_db.sqlite`.
- Every employer placement referral MUST pass through the **Human-in-the-Loop (HITL)** approval gate before being communicated as an official Sprints nomination.
