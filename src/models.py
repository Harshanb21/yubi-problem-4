from dataclasses import dataclass, asdict
from typing import Any

@dataclass(frozen=True)
class CallRecord:
    call_id: str
    transcript: str
    timestamp: str = ""
    agent_id: str = ""
    recording_consent: bool | None = None

@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    message: str
    evidence: str = ""

@dataclass(frozen=True)
class AuditResult:
    call_id: str
    status: str
    findings: tuple[Finding, ...]
    policy_version: str = "1.0.0"
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["findings"] = [asdict(item) for item in self.findings]
        return value
