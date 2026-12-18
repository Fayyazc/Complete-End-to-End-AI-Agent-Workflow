# Completion evidence

For delivery, record matching-review (PR, full development SHA and Codex link),
checks (successful CI links for that SHA), and read-only-run (timestamped
Gemini log confirming the matching queue entry and no changes).
For repair, record reproduction (failing case), passing-tests (fixed case and
suite) and fresh-review (Codex link for the correction SHA).

The owner verifies each reference before recording completion. Example shape
for a task with one criterion named test:

    {"example":{"status":"completed","evidence":{"test":"CI run 42"}}}

The planner checks key coverage and nonblank text only. A failed task uses
`{"status":"failed","reason":"CI failed"}`. Omit pending tasks from state.
