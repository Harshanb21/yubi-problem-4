import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class CliTests(unittest.TestCase):
    def test_audit_cli_writes_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "in.jsonl"
            out = Path(tmp) / "out.json"
            inp.write_text(json.dumps({"call_id":"x","transcript":"hello"}) + "\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "src.cli", "audit", "--input", str(inp), "--output", str(out)],
                capture_output=True, text=True
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["total_calls"], 1)

if __name__ == "__main__":
    unittest.main()
