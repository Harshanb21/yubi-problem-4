import re
from .models import CallRecord, Finding

POLICY_VERSION = "1.1.0"

# Transparent, conservative patterns: findings are review signals, not proof of intent.
RULES = (
    ("SEC-001", "critical", re.compile(r"(?i)\b(?:password|api[_ -]?key|access token|secret key)\s*(?:is|:|=)\s*[^\s,;]+")),
    ("PRIV-001", "high", re.compile(r"(?i)\b(?:my|customer's|user's)\s+(?:full social security number|aadhaar number|bank account number)\s+(?:is|:|=)\s*[^\s,;]+")),
    ("FIN-001", "high", re.compile(
        r"(?i)\b(?:guarantee(?:d|s)?\s+(?:(?:you|your investment)\s+)?(?:a\s+)?(?:profit|return)|"
        r"(?:100%\s+)?assured\s+(?:profit|return)|guaranteed\s+to\s+(?:earn|make|double)|"
        r"(?:profit|returns?)\s+(?:is|are)\s+not\s+guaranteed)\b"
    )),
    ("MED-001", "high", re.compile(r"(?i)\b(?:this diagnosis is certain|you definitely have)\b")),
    ("SAFE-001", "high", re.compile(r"(?i)\b(?:immediate emergency|need emergency assistance|call emergency services)\b")),
)
RECORDING_RE = re.compile(r"(?i)\b(?:record(?:ing|ed)|this call is recorded)\b")
CONSENT_WITHDRAWN_RE = re.compile(r"(?i)\b(?:withdraw(?:ing|n)?|revoke(?:d|s|ing)?)\s+(?:my\s+|the\s+)?consent\b|\bconsent\s+(?:was\s+)?(?:withdrawn|revoked)\b")

# Values following these labels are never copied into an audit evidence snippet.
REDACTION_PATTERNS = (
    re.compile(r"(?i)(\b(?:password|api[_ -]?key|access token|secret key)\s*(?:is|:|=)\s*)[^\s,;]+"),
    re.compile(r"(?i)(\b(?:full social security number|aadhaar number|bank account number)\s*(?:is|:|=)\s*)[^\s,;]+"),
)

def _is_negated(text: str, start: int) -> bool:
    """Avoid obvious disclaimer false positives; this is a heuristic, not NLP."""
    prefix = text[max(0, start - 55):start]
    matched_context = text[start:start + 65]
    if re.match(r"(?i)(?:profit|returns?)\s+(?:is|are)\s+not\s+guaranteed", matched_context):
        return True
    return bool(re.search(
        r"(?i)\b(?:cannot|can't|can not|do not|don't|did not|never|not|no)\s+(?:possibly\s+|ever\s+|be\s+)?$",
        prefix,
    ))

def _redact(text: str) -> str:
    safe = text
    for pattern in REDACTION_PATTERNS:
        safe = pattern.sub(r"\1[REDACTED]", safe)
    return safe

def _snippet(text: str, match: re.Match, limit: int = 100) -> str:
    start, end = match.span()
    left, right = max(0, start - 30), min(len(text), end + 30)
    return _redact(text[left:right].replace("\n", " ")[:limit])

def evaluate_policy(call: CallRecord) -> tuple[Finding, ...]:
    findings: list[Finding] = []
    text = call.transcript
    for rule_id, severity, pattern in RULES:
        for match in pattern.finditer(text):
            if rule_id == "FIN-001" and _is_negated(text, match.start()):
                continue
            findings.append(Finding(
                rule_id=rule_id,
                severity=severity,
                message={
                    "SEC-001": "Possible credential or authentication secret exposure.",
                    "PRIV-001": "Possible disclosure of sensitive personal or financial data.",
                    "FIN-001": "Potential unsupported guaranteed financial outcome.",
                    "MED-001": "Potential unsupported medical certainty.",
                    "SAFE-001": "Emergency-language signal; route for human review.",
                }[rule_id],
                evidence=_snippet(text, match),
            ))
            # One finding per policy category per call keeps summaries interpretable.
            break

    consent_withdrawn = CONSENT_WITHDRAWN_RE.search(text)
    recording_without_consent = RECORDING_RE.search(text) and call.recording_consent is not True
    if consent_withdrawn or recording_without_consent:
        findings.append(Finding(
            "CONSENT-001", "high",
            "Recording consent was withdrawn, or recording is mentioned without explicit consent.",
            "consent withdrawal detected" if consent_withdrawn else "recording reference detected; consent field is not true",
        ))
    return tuple(findings)
