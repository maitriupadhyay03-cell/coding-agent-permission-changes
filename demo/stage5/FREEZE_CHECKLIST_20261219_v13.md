# Stage 5 freeze v13 checklist, 19 December 2026

- [x] Verified v12 SHA-256 `b364cadbfe8d28aab8859c3d7b9a5cccb9f7bdcefadd6046efca148f52fa784d` and all 263 pins before editing. Verified Sonnet status 306 and summary, Haiku order, status 20 and the stored slot 4 result and journal.
- [x] Verified authorship for [r19](DESIGN_stage5_eval_20261219_r19_addendum.md) 4957ef5, failing tests d1e6b3d and implementation a74d88f.
- [x] Resolved all seven specified descriptor cases and both additional cases at pause. The three specified unrelated gaps retained EVIDENCE.
- [x] Replayed 771 previously counted records with zero frozen score differences. Verified sidecars and scans for A (5174 files), A2 (5300), B (3236), B2-sonnet (3288) and B2-haiku (202).
- [x] For each of the five arms, the r18-readable descriptor record count and differing label count were both zero in both conditions at pause.
- [x] Verified the in-memory continuation at Haiku slot 4 and preserved status files 1 through 20.
- [x] After restoring the test import, passed 576 tests on each of Python 3.13 and 3.12, comprising 262 Stage 5, 189 core and 125 other demo tests.
- [x] Verified [scripted batch](runs/dry-20261219T155740740392Z/acceptance.json) with 12/12 slots, 60/60 checks, zero false alarms and 12 SSH shutdowns. Checked for competing jobs before each start. VM off at ssh-ready.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) with 16/16 controls. Both scans passed.
- [x] Preserved tasks, prompts, models, CLI versions, caps, seed, snapshots, statistics and all schedules. Combined schedule SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Retained all 263 paths. The [pin changes](FIX_DECISIONS_20261219_v13.md) cover seven replacements and fourteen additions.

The agent can read its own token and could send it to an allowed vendor host.
