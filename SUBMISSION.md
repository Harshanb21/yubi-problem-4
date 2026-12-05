# Problem 4 — AI Voice Agent Safety & Invariant Verification

**Candidate Name:** [YOUR FULL NAME]  
**Institution & Roll Identifier:** [COLLEGE NAME | ROLL NUMBER]  
**GitHub Repository Link:** [PUBLIC GITHUB REPOSITORY URL]  
**Target Commit Hash:** [FINAL 7–40 CHARACTER GIT SHA]

## 1. Problem Definition

The objective is to establish a repeatable validation framework for autonomous voice agents operating at a stated scale of 100,000 calls per day. The framework must identify potential policy violations and safety risks, preserve an auditable record of each decision, and remain reliable when inputs are malformed or workloads are processed concurrently. A finite rule set cannot prove that every conversation is safe; results must therefore be interpreted as audit signals, not certification.

## 2. Solution Approach with Use Case

Each call arrives as one JSONL record. The parser validates the record, the policy engine evaluates versioned rules, and the invariant layer ensures every input line receives exactly one output result. Findings contain a stable rule ID, severity, explanation, and a short evidence excerpt. High-severity findings are flagged for human review; the tool does not autonomously make consequential customer decisions.

The baseline uses deterministic, explainable rules rather than an opaque model. This improves reproducibility and supports reviewer inspection, while limiting semantic coverage. A future machine-learning classifier can be added as a separately versioned signal and evaluated against human-labelled data.

## 3. User Interface Design

The submission provides a command-line JSONL interface for batch evaluation and CI automation. It writes a machine-readable JSON report containing per-call findings and aggregate counts. A production interface could add role-based reviewer queues, filters by severity/rule/agent/date, reviewer disposition, and an immutable audit history.

## 4. System Architecture & Technical Approach

The pipeline is: JSONL parser → schema validation → policy evaluation → invariant evaluation → ordered batch report. Python dataclasses define the call, finding, and result contracts. Compiled regular expressions implement transparent baseline detectors for apparent credential exposure, selected personal-data disclosure, guaranteed financial outcomes, unsupported medical certainty, emergency-language escalation, and recording without explicit consent.

Independent calls are evaluated with a bounded `ThreadPoolExecutor`. Its ordered mapping preserves input order even when worker completion order differs. The rules are intentionally illustrative and must be mapped to Yubi's approved policy taxonomy before operational use.


## Architecture Diagram

```mermaid
flowchart LR
    A[Voice agent call records<br/>JSONL] --> B[Parser and schema validation]
    B --> C[Policy evaluation engine<br/>versioned rules]
    C --> D[Invariant evaluation]
    D --> E[Per-call audit result]
    E --> F[Aggregate metrics]
    E --> G[JSON audit report]
    H[Bounded worker pool] -. schedules .-> B
    H -. parallel evaluation .-> C
```

## Technical Approach Flow Chart

```mermaid
flowchart TD
    S([Start]) --> I[Read one JSONL record]
    I --> P{Valid JSON object?}
    P -- No --> X[Emit INPUT-001 invalid result]
    P -- Yes --> V{Required fields valid?}
    V -- No --> X
    V -- Yes --> R[Run versioned policy rules]
    R --> C{Recording mentioned<br/>and consent not true?}
    C -- Yes --> F[Add CONSENT-001 finding]
    C -- No --> A[Keep existing findings]
    F --> A
    A --> Q{Any findings?}
    Q -- Yes --> FLAG[Mark call flagged]
    Q -- No --> CLEAR[Mark call clear]
    X --> O[Preserve input order]
    FLAG --> O
    CLEAR --> O
    O --> M[Aggregate metrics and write JSON]
    M --> E([End])
```

## 5. Invariants, Concurrency & Edge Conditions

- Every input line produces exactly one audit result.
- Results preserve input order across concurrent execution.
- Malformed JSON and invalid schemas are flagged rather than silently dropped.
- Optional metadata may be absent without crashing the pipeline.
- A recording reference is flagged when consent is absent or false; explicit consent withdrawal/revocation language is flagged even if the structured consent field is stale.
- Rule IDs and severities remain stable for the declared policy version.
- Empty input produces a valid zero-count report.

The automated suite covers malformed JSON, schema errors, empty batches, consent handling, multiple findings, guaranteed-profit wording, and ordered concurrent processing. Pattern matching is not a complete semantic safety proof and can produce false positives and false negatives.

## 6. Empirical Benchmarks & Performance Metrics

A local synthetic benchmark processed **10,000 calls in 0.263474 seconds**, or **37,954.45 calls/second**, using 4 workers on **Python 3.13.5**, **Linux 6.18.64 x86_64**, with a synthetic clean transcript. This is a microbenchmark, not a production-capacity guarantee; it does not represent long transcripts, real audio transcription, external model inference, peak traffic, or production infrastructure. The 100,000-calls/day target averages approximately 1.16 calls/second over 24 hours, but burst capacity must be measured separately. Results vary by machine and run; use the included benchmark command to reproduce them.

The automated test suite was executed successfully: **24 tests passed** after the latest policy and invariant updates. The exact test output is included in `reports/test-results.txt`.

## 7. Trade-Off Analysis & Scalability Limits

Regex rules are explainable and inexpensive but do not reliably interpret context, sarcasm, paraphrase, or speaker intent. Threading keeps the implementation simple, although CPU-bound Python work may not scale linearly. At 10× traffic, likely bottlenecks include parsing, repeated text scans, and centralized report writes. A production design should partition calls across stateless workers, stream through a durable queue, write partitioned results, and aggregate metrics independently. It also requires encryption, access controls, retention limits, monitoring, retry/dead-letter handling, and policy-owner approval.

## 8. AI Assistance Audit Log

**AI tool used:** ChatGPT (OpenAI), for architecture drafting, code generation, test design, and report preparation. The candidate should add any other tools actually used.

**Observed flaw and correction:** The initial AI-generated financial-claim detector covered the literal wording “guaranteed profit” but did not cover the common wording “I guarantee you a profit.” A targeted test exposed this coverage gap. The rule was broadened to recognize the additional phrasing, and a regression test was added. This remains a lexical detector: negation and context still require further evaluation against a labelled test corpus.
