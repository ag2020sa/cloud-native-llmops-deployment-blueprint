# ADR-0002: Use an LLM Gateway / Model Gateway

## Decision

All model calls must pass through a gateway/router component.

## Rationale

The gateway centralizes provider routing, fallback, rate limits, policy enforcement, audit metadata, cost budgets, and model versioning.

## Consequences

- Application code must not call model providers directly.
- Gateway interfaces must be tested.
- Provider secrets remain externalized.
