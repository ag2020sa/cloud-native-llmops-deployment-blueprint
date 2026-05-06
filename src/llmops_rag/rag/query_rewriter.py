def rewrite_query(query: str, language: str = "ar") -> str:
    """Baseline query normalizer.

    Production implementation may add Arabic normalization, typo correction,
    domain synonyms, and compliance-intent expansion.
    """
    return " ".join(query.strip().split())
