from dataclasses import dataclass

from ..settings import get_settings


@dataclass
class RoutingDecision:
    provider: str
    model_name: str
    reason: str
    fallback_enabled: bool = True


class ModelRouter:
    def decide(self, risk_level: str = "medium", tenant_id: str = "demo") -> RoutingDecision:
        settings = get_settings()
        return RoutingDecision(
            provider=settings.default_model_provider,
            model_name=settings.default_model_name,
            reason=f"default_provider_for_{settings.environment}_tenant_{tenant_id}_risk_{risk_level}",
        )
