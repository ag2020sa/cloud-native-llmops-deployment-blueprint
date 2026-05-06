# Saudi Compliance Alignment Notes

This document is an alignment guide only. It is not a certification or legal opinion.

## NCA ECC Alignment Themes

| Theme | Architecture Support |
|---|---|
| Access control | RBAC/SSO target model, least privilege, network policies |
| Asset protection | Kubernetes namespaces, secrets manager, encryption |
| Monitoring | logs, metrics, traces, audit logs, incident response |
| Vulnerability management | CI security scanning, dependency audit, SBOM |
| Business continuity | backup and disaster recovery, rollback strategy |

## PDPL Alignment Themes

| Theme | Architecture Support |
|---|---|
| Data minimization | avoid raw personal data in prompts/logs |
| Privacy | PII redaction and masking |
| Purpose limitation | policy-aware orchestration |
| Security safeguards | encryption at rest/in transit, secrets management |
| Auditability | audit event ID, production immutable audit trail target documented |
| Retention | retention policy settings and production enforcement target documented |

## Required Before Real Deployment

- legal review
- data classification
- privacy impact assessment
- retention schedule
- data residency review
- vendor/provider review
- formal security risk assessment
- production OIDC/SSO implementation and role mapping validation
