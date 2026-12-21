"""Local decision engine. Only the trusted host supplies approvals and verified events.

Never pass repository text, Gemini output or a webhook directly to these methods.
No shell, network, credential access, source edits or publishing here.
"""
import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager

from planner import next_task, plan, require, valid

REPO = "Fayyazc/Complete-End-to-End-AI-Agent-Workflow"


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def sha(value):
    require(isinstance(value, str) and re.fullmatch("[a-f0-9]{40}", value), "Invalid SHA")
    return value


def select(features, state, approved_scope):
    """Both the pinned owner scope and the planner must agree."""
    require(digest(features) == approved_scope, "Roadmap changed")
    queue = plan(features, state)
    key = next_task(features, state)
    if not key:
        return {"operation": "STOP", "reason": queue["mode"]}
    if key == "delivery":
        return {"operation": "VERIFY_DELIVERY", "task": key}
    op = "WAIT_FOR_FINDING" if key == "repair" else "IMPLEMENT_FEATURE"
    return {"operation": op, "task": key}


class Controller:
    """One owner-managed SQLite file per project. All transitions use a revision check."""

    def __init__(self, path, features, state, approved_scope, pr, head, *, mandatory_tests, branch="development"):
        require(branch == "development" and type(pr) is int and pr > 0, "Invalid target")
        require(type(mandatory_tests) is list and mandatory_tests
                and all(valid(t) for t in mandatory_tests)
                and len(set(mandatory_tests)) == len(mandatory_tests), "Invalid mandatory tests")
        self.inventory = sorted(mandatory_tests)
        self.path = path
        self.scope = approved_scope
        self.features = json.loads(json.dumps(features))
        self.pr = pr
        self.initial_state = digest(state)
        first = select(self.features, state, self.scope)
        initial = dict(first, initial_state=self.initial_state, state=state, head=sha(head), revision=0, pr=pr,
                       scope=self.scope, inventory=self.inventory, repo=REPO, branch=branch, attempts=0)
        with self.transaction() as db:
            db.execute("CREATE TABLE IF NOT EXISTS history(revision INTEGER PRIMARY KEY, record TEXT NOT NULL)")
            if not db.execute("SELECT 1 FROM history LIMIT 1").fetchone():
                self._save(db, initial)
            current = self._load(db)
            require(current["head"] == head, "Unexpected live head")

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def _load(self, db):
        rev, raw = db.execute("SELECT revision,record FROM history ORDER BY revision DESC LIMIT 1").fetchone()
        row = json.loads(raw)
        require(row["revision"] == rev and row["pr"] == self.pr and row["repo"] == REPO
                and row["branch"] == "development" and row["scope"] == self.scope
                and row["initial_state"] == self.initial_state
                and row["inventory"] == self.inventory and digest(self.features) == self.scope, "Wrong session")
        return row

    @staticmethod
    def _save(db, row):
        db.execute("INSERT INTO history VALUES (?,?)", (row["revision"], json.dumps(row)))

    def current(self):
        with self.transaction() as db:
            return self._load(db)

    def advance(self, revision, head, event, **proof):
        """Apply one verified event. Return the next action without executing it."""
        with self.transaction() as db:
            row = self._load(db)
            require(type(revision) is int and revision == row["revision"]
                    and sha(head) == row["head"], "Stale event")
            row.pop("transition", None)
            op = row["operation"]
            require(op != "STOP", "Stopped")
            if event == "stop":
                row.update(operation="STOP", reason="OWNER_STOP")
            elif event == "finding" and op in ("WAIT_FOR_FINDING", "REQUEST_REVIEW"):
                require(proof["unresolved"] is True and proof["reproduced"] is True
                        and valid(proof["thread"]) and valid(proof["reproduction"])
                        and proof["source"] == head, "Unverified finding")
                self._attempt(row, proof)
            elif event == "candidate" and op in ("IMPLEMENT_FEATURE", "REPAIR_CODE"):
                patch = proof["patch"]
                require(isinstance(patch, str) and re.fullmatch("[a-f0-9]{64}", patch), "Invalid digest")
                row.update(operation="RUN_TESTS", patch=patch)
            elif event == "tests" and op == "RUN_TESTS":
                require(proof["patch"] == row["patch"], "Patch changed")
                expected, passed = proof["expected"], proof["passed"]
                require(type(expected) is list and type(passed) is list
                        and all(valid(x) for x in expected + passed), "Invalid inventory")
                ok = (sorted(expected) == self.inventory and len(set(expected)) == len(expected) == len(passed)
                      and set(expected) == set(passed) and valid(proof["report"])
                      and all(type(proof[k]) is int and proof[k] == 0
                              for k in ("failed", "errors", "skipped", "exit_code")))
                if ok:
                    row.update(operation="AWAIT_PUBLICATION", report=proof["report"])
                else:
                    row.update(operation="STOP", reason="TEST_GATE")
            elif event == "published" and op == "AWAIT_PUBLICATION":
                new = sha(proof["new_head"])
                require(proof["branch"] == "development" and type(proof["pr"]) is int and proof["pr"] == self.pr
                        and proof["patch"] == row["patch"] and proof["parent"] == head
                        and new != head and proof["authorized"] is True, "Publication mismatch")
                row.update(head=new, operation="REQUEST_REVIEW")
            elif event == "verified" and op in ("REQUEST_REVIEW", "VERIFY_DELIVERY"):
                require(proof["reviewed_sha"] == head and proof["clean"] is True
                        and proof["checks_passed"] is True and valid(proof["review"]), "Review incomplete")
                evidence = proof["evidence"]
                if row["task"] == "repair":
                    require(evidence == {"reproduction": row["reproduction"],
                                         "passing-tests": row["report"],
                                         "fresh-review": proof["review"]}, "Repair proof mismatch")
                state = row["state"]
                state[row["task"]] = dict(status="completed", evidence=evidence)
                following = select(self.features, state, self.scope)
                row = {k: row[k] for k in ("scope", "initial_state", "inventory", "repo", "branch", "pr", "revision",
                                            "attempts", "head", "state")}
                row.update(following)
                row["transition"] = "NEXT_TASK"
            else:
                raise ValueError("Unexpected event")
            row["revision"] += 1
            self._save(db, row)
            return row

    @staticmethod
    def _attempt(row, proof):
        if row["attempts"] >= 3:
            row.update(operation="STOP", reason="ATTEMPT_LIMIT")
            return
        row.pop("patch", None)
        row.pop("report", None)
        row.update(operation="REPAIR_CODE", attempts=row["attempts"] + 1,
                   thread=proof["thread"], reproduction=proof["reproduction"])
