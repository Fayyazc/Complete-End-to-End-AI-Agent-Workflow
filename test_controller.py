import json
import tempfile
import unittest
from pathlib import Path

from controller import Controller, digest, select
from planner import handoff, plan


class ProgressionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "history.sqlite"
        self.tasks = [
            dict(id="repair", title="Repair", approved=True, requires=[],
                 criteria=["reproduction", "passing-tests", "fresh-review"]),
            dict(id="later", title="Later", approved=False, requires=[], criteria=["suite"]),
            dict(id="feature", title="Feature", approved=True, requires=["repair"], criteria=["suite"]),
        ]
        self.scope = digest(self.tasks)
        self.c = self.open()

    def open(self, head="a" * 40, **kw):
        return Controller(self.path, self.tasks, {}, self.scope, 3, head,
                          mandatory_tests=["one", "two"], **kw)

    def send(self, event, **proof):
        row = self.c.current()
        return self.c.advance(row["revision"], row["head"], event, **proof)

    def finding(self, **extra):
        data = dict(source=self.c.current()["head"], unresolved=True, reproduced=True,
                    thread="thread", reproduction="baseline")
        return self.send("finding", **dict(data, **extra))

    def submit_results(self, **extra):
        self.send("candidate", patch="b" * 64)
        data = dict(expected=["one", "two"], passed=["two", "one"], failed=0, errors=0,
                    skipped=0, exit_code=0, patch="b" * 64, report="docker")
        return self.send("tests", **dict(data, **extra))

    def publish(self, new_head="c" * 40, **extra):
        data = dict(new_head=new_head, parent=self.c.current()["head"], branch="development",
                    pr=3, patch="b" * 64, authorized=True)
        return self.send("published", **dict(data, **extra))

    def verify(self, **extra):
        data = dict(reviewed_sha="c" * 40, clean=True, checks_passed=True, review="review",
                    evidence={"reproduction": "baseline", "passing-tests": "docker",
                              "fresh-review": "review"})
        return self.send("verified", **dict(data, **extra))

    def test_real_queue_stays_idle_without_finding(self):
        features, state = [json.loads(Path(p).read_text()) for p in
                           ("FEATURES.json", "PROJECT_STATE.json")]
        result = select(features, state, digest(features))
        queue = plan(features, state)
        if queue["proposal"] == "repair":
            self.assertEqual(result["operation"], "WAIT_FOR_FINDING")
        self.assertEqual(queue, json.loads(Path("TASK_QUEUE.json").read_text()))

    def test_active_repair_waits(self):
        queue = plan(self.tasks, {"repair": {"status": "active"}})
        self.assertEqual(handoff(queue)["operation"], "WAIT_FOR_FINDING")
        self.assertEqual(self.c.current()["operation"], "WAIT_FOR_FINDING")
        with self.assertRaises(ValueError):
            self.send("candidate", patch="b" * 64)

    def test_hold_and_empty(self):
        self.assertEqual(select([], {}, digest([]))["reason"], "IDLE")
        state = {"repair": dict(status="failed", reason="CI")}
        self.assertEqual(select(self.tasks, state, self.scope)["reason"], "HOLD")

    def test_branches_and_scope(self):
        for branch in ("main", "ai-tasks", "ai-tasks-test"):
            with self.assertRaises(ValueError):
                self.open(branch=branch)
        self.tasks[1]["approved"] = True
        with self.assertRaises(ValueError):
            self.open()

    def test_unverified_finding(self):
        for values in (dict(source="d" * 40), dict(unresolved=False), dict(reproduced=False)):
            with self.assertRaises(ValueError):
                self.finding(**values)
        self.assertEqual(self.c.current()["attempts"], 0)

    def test_replay_and_restart(self):
        self.finding()
        self.c = self.open()
        with self.assertRaises(ValueError):
            self.c.advance(0, "a" * 40, "stop")
        self.assertEqual(self.c.current()["attempts"], 1)
        self.assertEqual(self.send("stop")["operation"], "STOP")
        with self.assertRaises(ValueError):
            self.open().advance(2, "a" * 40, "stop")

    def test_bad_results_stop(self):
        for i, data in enumerate((dict(expected=[], passed=[]), dict(skipped=1),
                                  dict(expected=['one'], passed=['one']),
                                  dict(failed=1), dict(errors=1), dict(exit_code=1),
                                  dict(passed=["one"]), dict(passed=["one", "one"]))):
            with self.subTest(data=data):
                self.path = self.path.with_name(str(i) + ".sqlite")
                self.c = self.open()
                self.finding()
                self.assertEqual(self.submit_results(**data)["reason"], "TEST_GATE")

    def test_publication_guard(self):
        self.finding()
        self.assertEqual(self.submit_results()["operation"], "AWAIT_PUBLICATION")
        for data in (dict(branch="main"), dict(pr=4), dict(authorized=False),
                     dict(patch="e" * 64), dict(new_head="a" * 40)):
            with self.assertRaises(ValueError):
                self.publish(**data)

    def test_automatic_progression(self):
        self.assertEqual(self.finding()["operation"], "REPAIR_CODE")
        self.submit_results()
        self.assertEqual(self.publish()["operation"], "REQUEST_REVIEW")
        for data in (dict(clean=False), dict(checks_passed=False), dict(evidence={}),
                     dict(reviewed_sha="a" * 40)):
            with self.assertRaises(ValueError):
                self.verify(**data)
        result = self.verify()
        self.assertEqual((result["transition"], result["operation"], result["task"]),
                         ("NEXT_TASK", "IMPLEMENT_FEATURE", "feature"))
        self.assertEqual(self.open("c" * 40).current(), result)
        self.assertNotIn("transition", self.send("candidate", patch="d" * 64))

    def test_attempt_limit_across_commits(self):
        for char in "cde":
            self.finding()
            self.submit_results()
            self.publish(char * 40)
            self.c = self.open(char * 40)
        self.assertEqual(self.finding()["reason"], "ATTEMPT_LIMIT")
