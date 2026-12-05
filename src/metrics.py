from collections import Counter
from .models import AuditResult


def summarize(results: list[AuditResult], input_count: int) -> dict:
    """Summarize results and verify result cardinality against source input count."""
    severities = Counter()
    rules = Counter()
    for result in results:
        for finding in result.findings:
            severities[finding.severity] += 1
            rules[finding.rule_id] += 1
    total = len(results)
    return {
        "input_records": input_count,
        "total_calls": total,
        "clear_calls": sum(result.status == "clear" for result in results),
        "flagged_calls": sum(result.status == "flagged" for result in results),
        "invalid_records": sum(result.status == "invalid" for result in results),
        "findings_by_severity": dict(sorted(severities.items())),
        "findings_by_rule": dict(sorted(rules.items())),
        "invariant_one_result_per_input": total == input_count,
    }
