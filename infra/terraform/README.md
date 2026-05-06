# Terraform Scaffold

This is a cloud-neutral Terraform scaffold. It intentionally does not create real cloud resources until a provider-specific implementation is selected.

Recommended modules:

- network/VPC or VNet
- Kubernetes cluster
- node pools: CPU and GPU
- private endpoints
- KMS
- container registry
- managed PostgreSQL
- managed Redis
- object storage
- observability workspace
