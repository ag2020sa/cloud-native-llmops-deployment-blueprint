terraform {
  required_version = ">= 1.6.0"
}

# Provider-specific resources intentionally omitted.
# Add aws/azurerm/google provider after choosing target cloud.

locals {
  project_name = var.project_name
  environment  = var.environment
}
