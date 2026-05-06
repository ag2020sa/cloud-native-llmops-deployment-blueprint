# Supply Chain Security

This document defines the current supply-chain evidence boundary.

## Current Baseline

The repository can generate local supply-chain evidence:

```bash
make supply-chain
```

The generated report includes:

- dependency SBOM-style component inventory from requirement files;
- hashes for key build and CI artifacts;
- Docker Compose image inventory;
- Docker image inspection for the local API image, including image ID, digest, size, OS, architecture, and healthcheck metadata when available;
- local availability checks for `syft`, `trivy`, `cosign`, and `docker`;
- conditional Syft SBOM, Trivy scan, and Cosign signature-discovery execution when those tools are installed;
- explicit claim boundary for image scanning/signing;
- image pinning checks for Docker Compose, Kubernetes, and Helm manifests.

Generated reports are written to `security/reports/supply-chain/` and ignored by git by default.

## Claim Boundary

Safe current claim:

```text
The project includes local supply-chain evidence generation with dependency inventory, build artifact hashes, local Docker image inspection, image pinning checks, and conditional Syft/Trivy/Cosign execution when tools are installed.
```

Not safe yet:

```text
Container images are production scanned, signed, published, or policy-enforced.
```

Current local evidence:

- Docker Compose image inventory has no `:latest` references.
- Qdrant is pinned as `qdrant/qdrant:v1.17.1@sha256:94728574965d17c6485dd361aa3c0818b325b9016dac5ea6afec7b4b2700865f`.
- The local API image `ghcr.io/example/llmops-rag-api:0.1.0` can be inspected with Docker when built locally.
- Tests prevent `:latest` image references in Docker Compose, Kubernetes, and Helm manifests.
- In the latest local environment, Docker was available and Syft, Trivy, and Cosign were not installed, so their report status is `tool_missing`.

## Production Target

Before production claims, CI/CD should:

1. build a versioned image;
2. generate a standard SBOM with Syft or equivalent;
3. scan the image with Trivy, Grype, or an approved scanner;
4. fail on configured critical/high vulnerabilities unless an exception is approved;
5. sign the image with Cosign using keyless, KMS, or organization-approved keys;
6. store SBOM, scan report, signature, and provenance as release artifacts;
7. verify signatures before deployment admission.
