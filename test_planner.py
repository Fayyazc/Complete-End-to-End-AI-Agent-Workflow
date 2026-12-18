import unittest
from planner import handoff, plan, unique


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.tasks = [dict(id=k, title=k, approved=True, requires=deps, criteria=["test"])
                      for k, deps in [("a", []), ("b", ["a"]), ("c", [])]]

    def reject(self, state):
        with self.assertRaises(ValueError):
            plan(self.tasks, state)

    def test_order(self):
        self.assertEqual(plan(self.tasks, {})["proposal"], "a")
        state = {"a": dict(status="completed", evidence={"test": "run 42"})}
        self.assertEqual(plan(self.tasks, state)["proposal"], "b")

    def test_unapproved_blocks_dependency(self):
        self.tasks[0]["approved"] = False
        self.assertEqual(plan(self.tasks, {})["proposal"], "c")
        self.reject({"a": dict(status="active")})

    def test_failed(self):
        result = plan(self.tasks, {"a": dict(status="failed", reason="CI")})
        self.assertEqual(result["mode"], "HOLD")
        self.assertIsNone(result["proposal"])

    def test_active(self):
        state = {"a": dict(status="active")}
        self.assertIsNone(plan(self.tasks, state)["proposal"])
        self.reject(dict(state, c=dict(status="active")))
        self.reject({"b": dict(status="active")})

    def test_missing_evidence(self):
        for proof in [{}, {"test": " "}, {"other": "ok"}]:
            self.reject({"a": dict(status="completed", evidence=proof)})
        self.reject({"a": dict(status="VERIFY_CHECKS")})

    def test_dependencies(self):
        for deps in [["unknown"], ["b"]]:
            self.tasks[0]["requires"] = deps
            self.reject({})

    def test_duplicates(self):
        self.tasks.append(self.tasks[0])
        self.reject({})
        with self.assertRaises(ValueError):
            unique([("a", 1), ("a", 2)])

    def test_approval_type(self):
        self.tasks[0]["approved"] = "true"
        self.reject({})

    def test_delivery_only(self):
        self.tasks[0]["id"] = "delivery"
        self.tasks[1]["requires"] = ["delivery"]
        result = handoff(plan(self.tasks, {"delivery": {"status": "active"}}))
        self.assertEqual(result, dict(operation="VERIFY_DELIVERY", task="delivery",
                                      requires="VERIFY_CHECKS"))

    def test_other_active_cannot_execute(self):
        self.assertEqual(handoff(plan(self.tasks, {"a": {"status": "active"}}))["operation"], "STOP")

    def test_proposal_is_inert(self):
        self.assertEqual(handoff(plan(self.tasks, {})),
                         dict(operation="REQUEST_APPROVAL", task="a"))

    def test_hold_and_idle_stop(self):
        for state in [{"a": {"status": "failed", "reason": "CI"}}, {}]:
            tasks = self.tasks if state else []
            self.assertEqual(handoff(plan(tasks, state))["operation"], "STOP")
