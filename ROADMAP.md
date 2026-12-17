# Review handoff roadmap

## 1. Install the relay

- [x] Merge setup PR #1 and verify .github/workflows/relay.yml on main.
- [x] Verify TEST ONLY in tasks.md on ai-tasks-test. This confirms publication only.

## 2. Verify live review delivery (current)

- [ ] Observe an automatic Codex review on a development PR to main. Record PR link and exact head SHA.
- [ ] Verify the matching review or inline comment appears in tasks.md on ai-tasks. Reactions and ordinary conversation comments do not exercise this path. If no issue is reported, wait for the next real change.
- [ ] Run Gemini once in read-only mode. Confirm the correct PR and findings and verify that unrelated or stale entries are skipped.

## 3. Verify one repair

- [ ] With owner authorization, correct one reproducible defect and run relevant tests. Confirm a new push triggers another review and old findings are not repeated as new work.
- [ ] Stop on failing checks or three correction attempts. The retry limit is an agent instruction until independently enforced.

## 4. Cloud operation and packaging

- [ ] Confirm remote automation access and verify a scheduled run while the local PC is offline. Record evidence and obtain approval before enabling unattended writes.
- [ ] After tests and owner approval, run manual BUNDLE on main with the exact current development SHA. Inspect reviewed-source and its source.zip. This is source packaging only.

Add a new product feature only when the owner supplies its scope and acceptance criteria. Record evidence before marking milestones complete.
