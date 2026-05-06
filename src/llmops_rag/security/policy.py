def requires_human_approval(action: str, risk_level: str) -> bool:
    high_risk_actions = {"send_external_message", "modify_record", "approve_policy", "legal_decision"}
    return risk_level == "high" or action in high_risk_actions


REGULATED_DOMAIN_TERMS = {
    "arabic": {
        "امتثال",
        "قانون",
        "قانوني",
        "لائحة",
        "سياسة",
        "موارد بشرية",
        "الموارد البشرية",
        "عامل",
        "موظف",
        "راتب",
        "إجازة",
        "فصل",
        "إنهاء",
        "حقوق",
    },
    "english": {
        "compliance",
        "legal",
        "law",
        "policy",
        "hr",
        "human resources",
        "employee",
        "salary",
        "leave",
        "termination",
        "rights",
    },
}


def is_regulated_domain_query(message: str) -> bool:
    normalized = message.casefold()
    return any(
        term in normalized
        for terms in REGULATED_DOMAIN_TERMS.values()
        for term in terms
    )


def evaluate_source_freshness_policy(
    *,
    message: str,
    risk_level: str,
    source_freshness_status: str,
) -> dict:
    regulated_domain = is_regulated_domain_query(message)
    stale_or_unknown = source_freshness_status in {"stale", "unknown", "mixed"}
    requires_review = risk_level == "high" or (regulated_domain and stale_or_unknown)

    reason_code = "allow"
    decision = "allow"
    if risk_level == "high":
        reason_code = "high_risk_request"
        decision = "human_review"
    elif regulated_domain and stale_or_unknown:
        reason_code = f"regulated_domain_{source_freshness_status}_sources"
        decision = "human_review"

    return {
        "decision": decision,
        "reason_code": reason_code,
        "regulated_domain": regulated_domain,
        "source_freshness_status": source_freshness_status,
        "requires_human_review": requires_review,
    }
