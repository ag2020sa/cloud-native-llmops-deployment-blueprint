# ADR-0003: RAG Quality Controls Are Required

## Decision

Retrieval quality must be treated as an independent system quality dimension.

## Required Signals

- retrieval precision/recall
- citation accuracy
- source freshness
- stale index detection
- hallucination risk score
- chunk/index version
- embedding model version

## Consequences

Evaluation gates should fail if retrieval quality drops below threshold.
