# Review handoff planner

ROADMAP.md defines the milestones. Delivery is recorded. Repair awaits a verified, reproducible finding.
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

## Automatic progression inside the trusted controller

The queue files above remain advisory. The controller tracks its own progress in a
private local SQLite ledger outside the checkout. It never rewrites GitHub state.
For this roadmap, the static proposal is repair and the controller waits for a
finding. A clean review alone cannot start a repair or complete it.

Use a reviewed local copy of controller.py and planner.py in a trusted host.
Pin digest(owner_reviewed_features) once outside the checkout. Supply the approved
initial state, PR number, live development head and independent mandatory test IDs
to Controller(path, features, state, approved_scope, pr, head, mandatory_tests=ids).
Keep the ledger across restarts. Use a separate ledger per PR and approval scope.
Do not replace a missing or damaged production ledger without reconciliation.

Read current() and submit verified results via advance(revision, head, event, **proof).
Each accepted event records one new revision and returns the next operation.
The host must serialize external work and deduplicate by ledger and revision.
SQLite rejects stale results. It cannot undo external side effects.

| Operation | Trusted event required | Result |
|---|---|---|
| WAIT_FOR_FINDING | finding at this SHA, open thread and reproducible failing case | REPAIR_CODE |
| IMPLEMENT_FEATURE or REPAIR_CODE | candidate with patch digest | RUN_TESTS |
| RUN_TESTS | tests bound to that patch with the complete mandatory inventory | AWAIT_PUBLICATION or STOP |
| AWAIT_PUBLICATION | published receipt from separately authorized publisher | REQUEST_REVIEW |
| REQUEST_REVIEW | verified clean review of the new SHA, passing checks and full evidence | NEXT_TASK transition |
| REQUEST_REVIEW | verified reproducible finding on the new head | REPAIR_CODE, maximum three attempts per PR |
| VERIFY_DELIVERY | verified review, checks and complete delivery evidence | NEXT_TASK transition |

NEXT_TASK selects the first approved dependency-ready item automatically. Failed
tasks hold the queue. Empty queues stop. Review events, repository files, agent
output and self-asserted approvals must never feed advance directly. The controller
checks consistency, not the authenticity of proof. Independently verify GitHub
thread state, source, diff, test reports, approval and publication before supplying
events. Treat an unexpected head as a reconciliation stop.

The existing read-only Antigravity observer has no execution or publication grant.
A trusted host integration is needed for live actions. Never grant the worker
access to the ledger, publisher credentials or owner approval store.

Run the controller regression suite alongside the existing tests in isolation.

    python -B planner.py --check
    python -B -m unittest -v test_planner handoff_tests.test_routing test_controller
