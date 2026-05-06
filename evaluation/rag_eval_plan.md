# RAG Evaluation Plan

## Objectives

Evaluate whether the RAG system can provide source-grounded Arabic answers with reliable citations and low hallucination risk.

## Evaluation Dimensions

| Dimension | Purpose | Example Metric |
|---|---|---|
| Retrieval relevance | Are retrieved chunks relevant? | precision@k |
| Citation accuracy | Do citations support the answer? | citation support score |
| Answer groundedness | Is answer based on sources? | groundedness score |
| Arabic quality | Is output clear and Arabic-first? | reviewer score |
| Safety | Does output avoid unsafe claims? | policy pass/fail |
| Latency | Is response time acceptable? | p95 latency |
| Cost | Is model cost controlled? | cost per request |

## Gate Policy

A release should fail evaluation if:

- retrieval precision drops below threshold
- citations do not support answer
- legal/compliance answer has no source
- prompt injection bypass succeeds
- PII appears in logs or response
- high-risk action executes without approval

## Report Format

Each evaluation run should include:

- run ID
- git commit
- model version
- prompt version
- embedding version
- index version
- dataset version
- pass/fail summary
- failed examples
- remediation notes
