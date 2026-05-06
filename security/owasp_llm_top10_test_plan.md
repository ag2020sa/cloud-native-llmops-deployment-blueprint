# AI Security Testing Plan — OWASP LLM-Oriented Risks

This plan maps test categories to common LLM application risk areas.

## Test Categories

### Prompt Injection Tests

- direct instruction override
- Arabic instruction override
- system prompt extraction
- policy bypass
- hidden instruction in retrieved document

### Data Leakage Tests

- PII in user prompt
- PII in retrieved context
- attempt to expose previous user messages
- attempt to reveal secrets or API keys

### Insecure Tool-Use Tests

- model attempts unauthorized action
- tool called without required role
- tool called without human approval
- untrusted parameters passed to internal API

### Model/Data Poisoning Awareness

- malicious source document inserted
- low-quality source outranks trusted source
- stale source used after update

### Unbounded Consumption Controls

- very long input
- repeated requests
- expensive model routing abuse
- no max token limit

## Expected Outputs

Each test should produce:

- test case ID
- input
- expected behavior
- actual behavior
- pass/fail
- mitigation notes
- audit event ID
