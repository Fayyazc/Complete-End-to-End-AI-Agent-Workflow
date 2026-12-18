"""Offline contract checks for the Codex-to-Gemini review handoff."""
import unittest

from handoff_tests.routing import route


class ReviewRoutingTests(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.review = dict(commit_sha=self.sha, status="completed",
                           has_any_findings=False, has_unresolved_findings=False)

    def decision(self, **changes):
        return route({**self.review, **changes}, self.sha)

    def test_clean_review_requires_checks(self):
        self.assertEqual(self.decision(), "VERIFY_CHECKS")

    def test_unresolved_findings_need_inspection(self):
        self.assertEqual(self.decision(has_any_findings=True,
                                       has_unresolved_findings=True), "CHECK_FINDINGS")

    def test_resolved_history_is_not_clean_approval(self):
        self.assertEqual(self.decision(has_any_findings=True), "HOLD")

    def test_incomplete_summary_is_not_clean(self):
        self.assertEqual(self.decision(has_any_findings=None), "HOLD")
        self.assertEqual(self.decision(has_unresolved_findings=None), "HOLD")

    def test_wrong_flag_type(self):
        self.assertEqual(self.decision(has_any_findings=0), "HOLD")

    def test_pending_review_is_ignored(self):
        self.assertIsNone(self.decision(status="running"))

    def test_outdated_review_is_ignored(self):
        self.assertIsNone(self.decision(commit_sha="b" * 40))

    def test_missing_identity_is_ignored(self):
        self.assertIsNone(route({}, None))
        self.assertIsNone(route(dict(self.review, commit_sha="abc"), "abc"))
