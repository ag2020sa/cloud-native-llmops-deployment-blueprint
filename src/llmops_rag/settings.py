from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the LLMOps RAG scaffold.

    This class intentionally avoids secrets in code. Configure secrets through
    environment variables, Kubernetes secrets, or cloud secret managers.
    """

    model_config = SettingsConfigDict(env_file=".env", env_prefix="LLMOPS_", extra="ignore")

    app_name: str = "cloud-native-llmops-rag"
    environment: str = "dev"
    log_level: str = "INFO"
    git_commit: str = "local"
    build_timestamp: str = "local"
    deployment_release_id: str = "local"

    default_model_provider: str = "mock"
    default_model_name: str = "mock-arabic-rag-model"
    prompt_version: str = "prompt-v1"

    app_host: str = "127.0.0.1"
    app_port: int = 8000
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "arabic_rag_docs"
    embedding_provider: str = "semantic-hash"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_version: str = "v1"
    embedding_dimensions: int = 64
    index_version: str = "demo-index-v1"
    audit_log_path: str = "audit_events.jsonl"
    human_review_store_mode: str = "auto"
    human_review_queue_path: str = "human_review_queue.json"
    human_review_table_name: str = "human_review_requests"
    audit_store_mode: str = "hash-chain-jsonl"
    audit_retention_days: int = 90
    audit_min_retention_days: int = 30
    audit_immutable_required: bool = False
    audit_require_production_store: bool = False
    eval_golden_set_path: str = "data/golden_sets/rag_goldens.yaml"
    evaluation_report_dir: str = "evaluation/reports"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_dsn: str = "postgresql://llmops:replace-with-demo-postgres-password@localhost:5432/llmops"
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_url: str = "redis://localhost:6379/0"

    enable_external_providers: bool = False
    enable_human_approval: bool = True
    rbac_enabled: bool = True
    admin_api_key: str = "replace-with-demo-admin-key"
    auth_mode: str = "demo-api-key"
    oidc_issuer: str = ""
    oidc_audience: str = ""
    oidc_jwks_url: str = ""
    oidc_allowed_algorithms: str = "RS256"
    oidc_role_claim: str = "roles"
    oidc_tenant_claim: str = "tid"
    oidc_subject_claim: str = "sub"
    oidc_admin_role: str = "admin"
    oidc_demo_hs256_secret: str = ""
    max_context_chunks: int = 5
    retrieval_min_score: float = 0.55


@lru_cache
def get_settings() -> Settings:
    return Settings()
