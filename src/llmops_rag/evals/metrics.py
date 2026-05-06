def citation_accuracy(expected_source_ids: set[str], actual_source_ids: set[str]) -> float:
    if not expected_source_ids:
        return 0.0
    return len(expected_source_ids & actual_source_ids) / len(expected_source_ids)


def retrieval_precision(expected_source_ids: set[str], actual_source_ids: list[str]) -> float:
    if not expected_source_ids or not actual_source_ids:
        return 0.0
    relevant = len(expected_source_ids & set(actual_source_ids))
    expected_relevant = min(len(expected_source_ids), len(actual_source_ids))
    return relevant / expected_relevant


def pass_fail(score: float, threshold: float) -> str:
    return "pass" if score >= threshold else "fail"
