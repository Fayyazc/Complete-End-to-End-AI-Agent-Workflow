# Review handoff roadmap

## 1. Install the relay

- [x] Merge setup PR #1 and verify .github/workflows/relay.yml on main.
- [x] Verify TEST ONLY in tasks.md on ai-tasks-test. This confirms publication only.

## 2. Verify live review delivery (completed)

- [x] Codex automatically reviewed [PR #2](https://github.com/Fayyazc/Complete-End-to-End-AI-Agent-Workflow/pull/2#issuecomment-7814626586) at `5d3be9678afd4aa1e0f9d4fab9c5e8daaa3fa5ff`. The completed summary reported no findings.
- [x] After a fresh review, match the open PR number and full development SHA to the entry in `ai-tasks:tasks.md`. A completed Codex summary with no findings should produce `VERIFY_CHECKS`. Verify the checks and acceptance criteria before requesting approval. A reaction or generic comment alone does not count.
- [x] Run Gemini once in read-only mode. Confirm the correct PR and findings and verify that unrelated or stale entries are skipped.

See [delivery evidence](PROJECT_STATE.json) for PR #3, its reviewed commit, CI runs and the read-only Gemini check.

## 3. Verify one repair (approved, awaiting a reproducible finding)

- [ ] With owner authorization, correct one reproducible defect and run relevant tests. Confirm a new push triggers another review and old findings are not repeated as new work.
- [ ] Stop on failing checks or three correction attempts. The retry limit is an agent instruction until independently enforced.

## 4. Cloud operation and packaging

- [ ] Confirm remote automation access and verify a scheduled run while the local PC is offline. Record evidence and obtain approval before enabling unattended writes.
- [ ] After tests and owner approval, run manual BUNDLE on main with the exact current development SHA. Inspect reviewed-source and its source.zip. This is source packaging only.

Add a new product feature only when the owner supplies its scope and acceptance criteria. Record evidence before marking milestones complete.
