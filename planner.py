"""Generate an advisory queue. Never execute task text or mutate progress."""
import json
import sys
from pathlib import Path


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def valid(value):
    return isinstance(value, str) and bool(value.strip())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plan(features, state):
    tasks = {}
    require(isinstance(features, list) and isinstance(state, dict), "Invalid inputs")
    for task in features:
        require(isinstance(task, dict) and set(task) == {
            "id", "title", "approved", "requires", "criteria"}, "Invalid task fields")
        key = task["id"]
        require(valid(key) and key == key.strip() and key not in tasks, "Invalid or duplicate id")
        require(valid(task["title"]) and type(task["approved"]) is bool, key)
        for field in ("requires", "criteria"):
            items = task[field]
            require(isinstance(items, list) and all(map(valid, items))
                    and len(set(items)) == len(items), key)
        require(task["criteria"], "Missing criteria")
        tasks[key] = task
    require(state.keys() <= tasks.keys(), "Unknown state id")
    seen = set()
    while len(seen) < len(tasks):
        layer = {k for k, t in tasks.items() if set(t["requires"]) <= seen} - seen
        require(layer, "Unknown dependency or cycle")
        seen.update(layer)

    done, active, failed = set(), [], []
    for key, row in state.items():
        task = tasks[key]
        require(task["approved"] and isinstance(row, dict), key)
        status = row.get("status")
        if status == "completed":
            proof = row.get("evidence")
            require(set(row) == {"status", "evidence"} and isinstance(proof, dict)
                    and set(proof) == set(task["criteria"]) and all(map(valid, proof.values())), key)
            done.add(key)
        elif status == "failed":
            require(set(row) == {"status", "reason"} and valid(row["reason"]), key)
            failed.append(key)
        else:
            require(row == {"status": "active"}, key)
            active.append(key)
    require(len(active) <= 1 and not (active and failed), "Conflicting work")
    for key in state:
        require(set(tasks[key]["requires"]) <= done, "Unmet prerequisite")
    ready = [k for k, t in tasks.items() if k not in state and t["approved"]
             and set(t["requires"]) <= done]
    mode = "HOLD" if failed else "ACTIVE" if active else "PROPOSE" if ready else "IDLE"
    return dict(mode=mode, active=active, failed=sorted(failed), completed=sorted(done),
                proposal=ready[0] if mode == "PROPOSE" else None)


def next_task(features, state):
    """Select one dependency-ready task. Never skip a failure or active task."""
    queue = plan(features, state)
    if queue["mode"] == "ACTIVE":
        return queue["active"][0]
    return queue["proposal"]


def handoff(queue):
    """Map planning state to a fixed read-only worker operation."""
    mode = queue["mode"]
    if mode == "ACTIVE" and queue["active"] == ["delivery"]:
        return dict(operation="VERIFY_DELIVERY", task="delivery", requires="VERIFY_CHECKS")
    if mode == "ACTIVE" and queue["active"] == ["repair"]:
        return dict(operation="WAIT_FOR_FINDING", task="repair", requires="CHECK_FINDINGS")
    if mode == "PROPOSE":
        return dict(operation="REQUEST_APPROVAL", task=queue["proposal"])
    return dict(operation="STOP", reason=mode)


if __name__ == "__main__":
    data = [json.loads(Path(p).read_text(encoding="utf8"), object_pairs_hook=unique)
            for p in ("FEATURES.json", "PROJECT_STATE.json")]
    queue = plan(*data)
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("Usage: python planner.py [--check]")
    for name, record in [("TASK_QUEUE.json", queue), ("GEMINI_TASK.json", handoff(queue))]:
        output = json.dumps(record, indent=2) + "\n"
        path = Path(name)
        if sys.argv[1:]:
            require(path.read_text(encoding="utf8") == output,
                    f"Stale {name}. Run python planner.py and commit both snapshots")
        else:
            path.write_text(output, encoding="utf8")
        print(output)
