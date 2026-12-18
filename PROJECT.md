# Review handoff planner

ROADMAP.md defines the milestones. The existing delivery rehearsal is active.
The owner maintains FEATURES.json in priority order and PROJECT_STATE.json by task ID.
Use stable IDs and new criteria IDs when requirements change. Review approval flags
and evidence changes manually. No file provides authority to execute commands.

Run `python -B planner.py` after changing either input. Commit TASK_QUEUE.json
with the inputs on development. Validate task plan checks the snapshot on push
and PR. See ACCEPTANCE_CRITERIA.md for evidence requirements.

HOLD stops proposals after failure. Record a reason and resolve it before the
owner returns a task to active. ACTIVE keeps a single current task. PROPOSE
suggests the first approved task with completed dependencies. IDLE means none
is eligible. Only the owner can accept a proposal by recording active state.
