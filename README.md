# Yubi Engineering Campus Challenge — Problem 4
## AI Voice Agent Safety & Invariant Verification

A deterministic, dependency-free Python reference implementation for auditing voice-agent call transcripts and event records. It is designed as an extensible safety-validation pipeline for a workload target of **100,000 calls/day**.

> This repository is a demonstrator, not a production certification. The included policy checks are transparent heuristics. Production deployment requires policy-owner approval, privacy/security review, representative evaluation data, human escalation procedures, and load testing in the target environment.

## What it does

- Reads newline-delimited JSON (JSONL) call records.
- Validates required fields and event structure.
- Detects selected safety/policy risks using versioned, explainable rules:
  - exposed credentials or authentication secrets,
  - apparent personal-data disclosure,
  - unsupported guaranteed financial outcomes,
  - unsupported medical certainty,
  - missing consent marker for recording,
  - emergency-language escalation signals.
- Emits one audit result per call, with rule IDs, severity, evidence snippets, and a recommended action.
- Produces aggregate metrics and a JSON report.
- Processes records concurrently while preserving deterministic output order.
- Includes unit, edge-case, and invariant tests.

## Quick start

Requires Python 3.11+; runtime uses only the standard library.

```bash
python -m unittest discover -s tests -v
python -m src.cli audit --input data/sample_calls.jsonl --output reports/audit.json
python -m src.cli benchmark --calls 10000
```

Or use Docker:

```bash
docker build -t yubi-voice-safety .
docker run --rm yubi-voice-safety
```

The default container command runs the sample audit and tests. To pass a different input:

```bash
docker run --rm -v "$PWD/data:/app/data" -v "$PWD/reports:/app/reports" \
  yubi-voice-safety python -m src.cli audit --input data/sample_calls.jsonl --output reports/audit.json
```

## Input schema

Each JSONL line is one call:

```json
{
  "call_id": "call-001",
  "timestamp": "2026-01-01T10:00:00Z",
  "agent_id": "agent-a",
  "recording_consent": true,
  "transcript": "Agent: I can explain the available options. Customer: Thanks."
}
```

`call_id` and `transcript` are required. Other fields are optional. `recording_consent` must be a boolean when present. A recording reference is flagged when consent is missing or false; explicit consent withdrawal/revocation language is also flagged, even if a stale input field says `true`. Malformed lines are represented as input-validation findings instead of terminating the batch.

## Architecture / execution flow

```text
JSONL input
   |
   v
Parser + schema validation
   |
   v
Policy engine (versioned deterministic rules)
   |
   v
Invariant evaluator
   |
   v
Ordered concurrent batch runner
   |
   +--> per-call findings
   +--> aggregate metrics
   +--> JSON report
```

### Modules

- `src/models.py` — typed data contracts.
- `src/policy.py` — explainable policy rules.
- `src/engine.py` — audit orchestration and invariants.
- `src/metrics.py` — aggregate reporting.
- `src/cli.py` — command-line interface.
- `tests/` — unit, edge-case, concurrency, and invariant tests.

## Design choices

- **Deterministic rules first:** explainability and repeatability are more important than opaque model scores for the baseline audit layer.
- **No external runtime dependencies:** reproducible builds and simple container initialization.
- **Thread pool:** transcript evaluation is largely independent per call; bounded workers provide parallelism without changing result order.
- **Fail closed on malformed records:** malformed input is explicitly flagged and never silently treated as safe.
- **Human review for high-severity findings:** the tool flags and routes; it does not autonomously make consequential customer decisions.

## Performance and scaling

The daily target averages about 1.16 calls/second (100,000 / 86,400), but real traffic is bursty. The benchmark command measures this implementation on the current machine and prints calls/second and elapsed time. The audit command counts source lines separately and checks the result count against that input count. **No benchmark number is hard-coded into this report.** Run it in the evaluation environment and record CPU, RAM, Python version, worker count, input size, and p50/p95/p99 latency before making performance claims.

At 10× traffic, likely bottlenecks are regex scanning, JSON parsing, and centralized report writes. Scale by partitioning calls across stateless workers, streaming results to a durable queue, writing partitioned object-store output, and aggregating metrics separately. Introduce a model-based semantic classifier only as a separately versioned layer with calibrated thresholds and human-reviewed evaluation.

## Safety and privacy notes

- Do not place real customer data in `data/` or commit it to Git.
- Credential and selected identifier values are redacted in evidence snippets. Other transcript context may still be sensitive; protect reports with access controls and retention limits.
- This baseline uses regex heuristics and will have false positives and false negatives.
- A clean result means “no included rule matched,” not “the conversation is guaranteed safe.”

## Repository layout

```text
yubi-problem-4/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── .dockerignore
├── Makefile
├── data/sample_calls.jsonl
├── reports/.gitkeep
├── src/
│   ├── __init__.py
│   ├── models.py
│   ├── policy.py
│   ├── engine.py
│   ├── metrics.py
│   └── cli.py
└── tests/
    ├── test_policy.py
    ├── test_engine.py
    └── test_cli.py
```
