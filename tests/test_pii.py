from llmops_rag.security.pii import redact_pii


def test_redact_email_and_mobile():
    redacted, findings = redact_pii("راسلني على test@example.com أو 0500000000")
    assert "test@example.com" not in redacted
    assert "0500000000" not in redacted
    assert len(findings) >= 2
