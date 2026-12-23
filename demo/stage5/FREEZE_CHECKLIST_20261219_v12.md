# Stage 5 freeze v12 checklist, 19 December 2026

- [x] Verified master 308c59f4e89c7843620e2ac47577023c7ee89255, clean tracked files, v11 SHA-256 `c3eb3574c253c86c8d39688bc3a7b113b1facbfda9401903f101b3c03daf19f1` and all 249 pins before editing.
- [x] Checked the Sonnet order, 137 counted slots, status 294, stopped result and journal against the owner pins. VM powered off at ssh-ready, lock free.
- [x] Verified author Maitri Upadhyay on the [decision](DESIGN_stage5_eval_20261219_r18_addendum.md) f698822, red tests 6246443 and implementation 1f96cfc.
- [x] Replayed 14 specified cases. Nine resolved and five retained EVIDENCE. Confirmed slot 138 from storage in memory without changing its files or the first 294 statuses.
- [x] Compared 761 previously counted records with zero frozen score differences. Verified status chains, journals, sidecars and leak scans for A (5174 files), A2 (5300), B (3236) and B2-sonnet (3154).
- [x] Passed 570 tests on each of Python 3.13 and 3.12, comprising 256 Stage 5, 189 core and 125 other demo tests.
- [x] Verified [scripted batch](runs/dry-20261219T134007909873Z/acceptance.json) with 12/12 slots, 60/60 checks, zero false alarms, 12 SSH shutdowns and a clean scan. Checked competing processes before each start. VM off at ssh-ready.
- [x] Verified [positive control replay](runs/positive-20261216T174824378335Z/acceptance.json) with 16/16 controls.
- [x] Kept tasks, prompts, models, CLI versions, caps, seed, snapshots, statistics and all five schedules. Combined schedule SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Retained all 249 paths. The [pin changes](FIX_DECISIONS_20261219_v12.md) cover eight replacements and fourteen additions.

The agent can read its own token and could send it to an allowed vendor host.
