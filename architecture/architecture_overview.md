# Architecture Overview

## Goal

Design a secure, observable, governed, cloud-native deployment blueprint for Arabic RAG and LLM applications.

## Canonical Final Design

The canonical final architecture visual is:

```text
architecture/cloud_native_llmops_deployment_blueprint_v2_4k.png
```

Treat this image as the primary design baseline for documentation, implementation planning, portfolio material, and review discussions. If any lower-resolution visual, Mermaid diagram, or written summary conflicts with the 4K visual, update the secondary artifact to match the 4K visual.

## Core Pattern

```text
Client -> API Gateway/WAF -> FastAPI -> Orchestrator -> RAG Pipeline -> LLM Gateway -> Model Provider -> Guardrails -> Response -> Observability/Audit
```

## Cloud Environment

The architecture assumes a cloud boundary across AWS, Azure, or GCP patterns:

- VPC / VNet
- Public subnet for ingress
- Private app subnet for APIs and orchestration
- Private data subnet for vector DB, PostgreSQL, Redis
- Private model subnet for local model serving
- Private endpoints for provider services
- Cloud KMS for encryption keys
- DNS and controlled NAT/egress

## Why This Matters

LLM applications differ from traditional APIs because they introduce:

- non-deterministic model outputs
- prompt-injection risk
- retrieval quality risk
- hallucination risk
- cost unpredictability
- sensitive data leakage risk
- model/provider dependency risk
- evaluation drift

This blueprint addresses those risks through gateway, guardrails, evaluation, observability, and audit patterns.
