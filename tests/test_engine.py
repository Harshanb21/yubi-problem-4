import json
import unittest
from src.engine import audit_one, audit_batch, parse_call
from src.metrics import summarize


class EngineTests(unittest.TestCase):
    def test_malformed_json_is_result_not_crash(self):
        result = audit_one("{bad", 1)
        self.assertEqual(result.status, "invalid")
        self.assertEqual(result.findings[0].rule_id, "INPUT-001")

    def test_schema_validation(self):
        with self.assertRaises(ValueError):
            parse_call(json.dumps({"call_id": "x"}), 1)

    def test_non_object_rejected(self):
        with self.assertRaises(ValueError):
            parse_call("[]", 1)

    def test_empty_batch(self):
        results = audit_batch([])
        self.assertEqual(summarize(results, input_count=0), {
            "input_records": 0, "total_calls": 0, "clear_calls": 0,
            "flagged_calls": 0, "invalid_records": 0,
            "findings_by_severity": {}, "findings_by_rule": {},
            "invariant_one_result_per_input": True
        })

    def test_one_result_per_input_and_order_preserved(self):
        rows = [json.dumps({"call_id": f"id-{i}", "transcript": "hello"}) for i in range(50)]
        rows.insert(10, "{broken")
        results = audit_batch(iter(rows), workers=4)
        self.assertEqual(len(results), len(rows))
        self.assertEqual(results[0].call_id, "id-0")
        self.assertEqual(results[10].status, "invalid")
        self.assertEqual(results[11].call_id, "id-10")
        self.assertTrue(summarize(results, input_count=len(rows))["invariant_one_result_per_input"])

    def test_invariant_detects_missing_result(self):
        results = audit_batch([json.dumps({"call_id": "x", "transcript": "hello"})])
        self.assertFalse(summarize(results, input_count=2)["invariant_one_result_per_input"])

    def test_invalid_consent_type_rejected(self):
        with self.assertRaises(ValueError):
            parse_call(json.dumps({"call_id":"x","transcript":"hi","recording_consent":"yes"}), 1)

    def test_invalid_optional_field_types_rejected(self):
        for field in ("timestamp", "agent_id"):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    parse_call(json.dumps({"call_id":"x", "transcript":"hi", field: 123}), 1)

    def test_duplicate_call_ids_are_not_silently_dropped(self):
        row = json.dumps({"call_id": "same", "transcript": "hello"})
        results = audit_batch([row, row], workers=2)
        self.assertEqual(len(results), 2)
        self.assertEqual([r.call_id for r in results], ["same", "same"])

    def test_workers_must_be_positive(self):
        with self.assertRaises(ValueError):
            audit_batch([], workers=0)


if __name__ == "__main__":
    unittest.main()
