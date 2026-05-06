# Admin UI

Static FastAPI-served console for the Cloud-Native LLMOps Deployment Blueprint.

Routes:

- `/ui/` serves the console.
- `/` redirects to `/ui/`.

The UI calls the existing API endpoints for RAG, readiness, evaluation, audit lookup, and pending human-review items. It is a portfolio/admin console baseline, not a production SSO-protected admin frontend or a full case-management system.
