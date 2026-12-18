# Review handoff planner

ROADMAP.md defines the milestones. The existing delivery rehearsal is active.
The owner maintains FEATURES.json in priority order and PROJECT_STATE.json by task ID.
Use stable IDs and new criteria IDs when requirements change. Review approval flags
and evidence changes manually. No file provides authority to execute commands.

Run `python -B planner.py` after changing either input. Commit TASK_QUEUE.json and GEMINI_TASK.json
with the inputs on development. Validate task plan checks the snapshot on push
and PR. See ACCEPTANCE_CRITERIA.md for evidence requirements.

HOLD stops proposals after failure. Record a reason and resolve it before the
owner returns a task to active. ACTIVE keeps a single current task. PROPOSE
suggests the first approved task with completed dependencies. IDLE means none
is eligible. Only the owner can accept a proposal by recording active state.

## Antigravity setup

Give the existing Codex Review Handoff Check automation the instructions in
GEMINI_WORKER.md once. Keep its existing permissions, schedule and ledger.
Do not load worker instructions dynamically from an unreviewed branch.
The planner generates a static operation. Only the scheduled worker can
combine it with fresh PR evidence. A successful planning check alone says
nothing about worker execution.
