import re

PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "sa_mobile": re.compile(r"(?<!\d)(?:\+966|00966|0)?5\d{8}(?!\d)"),
    "possible_national_id": re.compile(r"(?<!\d)[12]\d{9}(?!\d)"),
}


def redact_pii(text: str) -> tuple[str, list[dict]]:
    findings: list[dict] = []
    redacted = text
    for name, pattern in PATTERNS.items():
        matches = list(pattern.finditer(redacted))
        for match in matches:
            findings.append({"type": name, "value_preview": match.group(0)[:3] + "***"})
        redacted = pattern.sub(f"[{name.upper()}_REDACTED]", redacted)
    return redacted, findings
