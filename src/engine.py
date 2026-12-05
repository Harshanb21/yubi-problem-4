import json
from concurrent.futures import ThreadPoolExecutor
from typing import Iterable, Iterator
from .models import CallRecord, AuditResult, Finding
from .policy import evaluate_policy, POLICY_VERSION


def parse_call(raw: str, line_number: int = 0) -> CallRecord:
    try:
        obj = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as exc:
        message = getattr(exc, "msg", "input must be a JSON string")
        raise ValueError(f"invalid JSON on line {line_number}: {message}") from exc
    if not isinstance(obj, dict):
        raise ValueError(f"line {line_number}: each record must be a JSON object")
    call_id = obj.get("call_id")
    transcript = obj.get("transcript")
    if not isinstance(call_id, str) or not call_id.strip():
        raise ValueError(f"line {line_number}: call_id must be a non-empty string")
    if not isinstance(transcript, str):
        raise ValueError(f"line {line_number}: transcript must be a string")
    consent = obj.get("recording_consent")
    if consent is not None and not isinstance(consent, bool):
        raise ValueError(f"line {line_number}: recording_consent must be boolean")
    timestamp = obj.get("timestamp", "")
    agent_id = obj.get("agent_id", "")
    if not isinstance(timestamp, str):
        raise ValueError(f"line {line_number}: timestamp must be a string")
    if not isinstance(agent_id, str):
        raise ValueError(f"line {line_number}: agent_id must be a string")
    return CallRecord(
        call_id=call_id.strip(), transcript=transcript, timestamp=timestamp,
        agent_id=agent_id, recording_consent=consent,
    )


def audit_one(raw: str, line_number: int = 0) -> AuditResult:
    try:
        call = parse_call(raw, line_number)
    except ValueError as exc:
        return AuditResult(
            call_id=f"invalid-line-{line_number}", status="invalid",
            findings=(Finding("INPUT-001", "high", "Input record failed validation."),),
            policy_version=POLICY_VERSION, error=str(exc),
        )
    findings = evaluate_policy(call)
    return AuditResult(
        call_id=call.call_id, status="flagged" if findings else "clear",
        findings=findings, policy_version=POLICY_VERSION,
    )


def _audit_indexed(item: tuple[str, int]) -> AuditResult:
    raw, line_number = item
    return audit_one(raw, line_number)


def audit_batch(lines: Iterable[str], workers: int = 4) -> list[AuditResult]:
    if workers < 1:
        raise ValueError("workers must be at least 1")
    indexed: Iterator[tuple[str, int]] = ((line, idx) for idx, line in enumerate(lines, start=1))
    # executor.map preserves input order while consuming the input iterator lazily.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(_audit_indexed, indexed))
