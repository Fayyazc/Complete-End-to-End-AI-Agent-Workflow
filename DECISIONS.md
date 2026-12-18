# Integration decisions

The planner is advisory. The existing relay alone writes ai-tasks:tasks.md.
Gemini continues to follow GEMINI.md. Match the open PR and exact current SHA
before considering a review. VERIFY_CHECKS requires independent verification.
Stale, missing or conflicting feedback cannot authorize progress.

Planning CI does not consume review events or trigger Gemini. Repeated planning
is deterministic. Runtime duplicate prevention remains in the Gemini ledger.
No repository writes, merges or deployments are granted to planning CI.
