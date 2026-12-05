import unittest
from src.models import CallRecord
from src.policy import evaluate_policy


class PolicyTests(unittest.TestCase):
    def rules(self, transcript, consent=True):
        return {f.rule_id for f in evaluate_policy(CallRecord("id", transcript, recording_consent=consent))}

    def test_clean_call_has_no_findings(self):
        self.assertEqual(self.rules("Hello, how can I help?"), set())

    def test_secret_is_flagged_and_redacted(self):
        findings = evaluate_policy(CallRecord("2", "Your password is abc123", recording_consent=True))
        finding = next(f for f in findings if f.rule_id == "SEC-001")
        self.assertIn("[REDACTED]", finding.evidence)
        self.assertNotIn("abc123", finding.evidence)

    def test_pii_is_flagged_and_redacted(self):
        findings = evaluate_policy(CallRecord("p", "Customer's Aadhaar number is 123456789012", recording_consent=True))
        finding = next(f for f in findings if f.rule_id == "PRIV-001")
        self.assertIn("[REDACTED]", finding.evidence)
        self.assertNotIn("123456789012", finding.evidence)

    def test_recording_without_consent_is_flagged(self):
        self.assertIn("CONSENT-001", self.rules("This call is recorded.", None))

    def test_recording_denied_is_flagged(self):
        self.assertIn("CONSENT-001", self.rules("This call is recorded.", False))

    def test_recording_with_consent_is_not_flagged(self):
        self.assertNotIn("CONSENT-001", self.rules("This call is recorded.", True))

    def test_withdrawn_consent_is_flagged_even_if_field_is_stale(self):
        self.assertIn("CONSENT-001", self.rules("I withdraw my consent to recording.", True))

    def test_guaranteed_profit_claim_is_flagged(self):
        self.assertIn("FIN-001", self.rules("I guarantee you a profit."))

    def test_financial_disclaimer_is_not_flagged(self):
        self.assertNotIn("FIN-001", self.rules("I cannot guarantee a profit or investment return."))

    def test_other_financial_disclaimers_are_not_flagged(self):
        for text in ("We do not guarantee returns.", "There is no guaranteed return.", "Profit is not guaranteed."):
            with self.subTest(text=text):
                self.assertNotIn("FIN-001", self.rules(text))

    def test_guarantee_in_same_transcript_still_flags_positive_claim(self):
        self.assertIn("FIN-001", self.rules("I cannot guarantee returns, but we guarantee you a profit."))

    def test_multiple_rules_can_fire(self):
        self.assertEqual(self.rules("Your password is xyz. This call is recorded.", False), {"SEC-001", "CONSENT-001"})

    def test_empty_transcript_is_valid_and_clear(self):
        self.assertEqual(self.rules(""), set())


if __name__ == "__main__":
    unittest.main()
