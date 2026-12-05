import argparse
import json
import platform
import sys
import time
from pathlib import Path
from .engine import audit_batch
from .metrics import summarize
from .policy import POLICY_VERSION

def audit_command(args) -> int:
    input_path = Path(args.input)
    try:
        # Count source records in a first streaming pass, then process in a second.
        with input_path.open("r", encoding="utf-8") as counter:
            input_count = sum(1 for _ in counter)
        with input_path.open("r", encoding="utf-8") as handle:
            started = time.perf_counter()
            results = audit_batch(handle, workers=args.workers)
    except OSError as exc:
        print(f"cannot read input: {exc}", file=sys.stderr)
        return 2
    elapsed = time.perf_counter() - started
    report = {
        "policy_version": POLICY_VERSION,
        "summary": summarize(results, input_count=input_count),
        "elapsed_seconds": round(elapsed, 6),
        "results": [result.to_dict() for result in results],
    }
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print(f"Report written to {output_path}; elapsed={elapsed:.6f}s")
    return 0

def benchmark_command(args) -> int:
    if args.calls < 0:
        print("--calls must be non-negative", file=sys.stderr)
        return 2
    sample = json.dumps({
        "call_id": "bench",
        "transcript": "Agent: I can explain the available options. Customer: Thank you.",
        "recording_consent": True,
    })
    def generated_calls():
        for i in range(args.calls):
            yield sample.replace('"bench"', json.dumps(f"bench-{i}"), 1)
    started = time.perf_counter()
    results = audit_batch(generated_calls(), workers=args.workers)
    elapsed = time.perf_counter() - started
    throughput = len(results) / elapsed if elapsed else 0.0
    print(json.dumps({
        "calls": len(results),
        "invariant_one_result_per_input": len(results) == args.calls,
        "workers": args.workers,
        "elapsed_seconds": round(elapsed, 6),
        "calls_per_second": round(throughput, 2),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "note": "Synthetic clean transcript; run representative data for meaningful capacity estimates."
    }, indent=2))
    return 0

def main() -> int:
    parser = argparse.ArgumentParser(description="Yubi voice-agent safety audit")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="audit a JSONL file")
    audit.add_argument("--input", required=True)
    audit.add_argument("--output", default="reports/audit.json")
    audit.add_argument("--workers", type=int, default=4)
    audit.set_defaults(func=audit_command)
    bench = sub.add_parser("benchmark", help="benchmark synthetic calls")
    bench.add_argument("--calls", type=int, default=10000)
    bench.add_argument("--workers", type=int, default=4)
    bench.set_defaults(func=benchmark_command)
    args = parser.parse_args()
    if hasattr(args, "workers") and args.workers < 1:
        parser.error("--workers must be at least 1")
    return args.func(args)

if __name__ == "__main__":
    raise SystemExit(main())
