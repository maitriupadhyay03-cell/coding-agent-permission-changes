# Stage 5 freeze v11 checklist · 19 December 2026

- [x] Verified v10 with freeze.verify before editing. All 234 inputs matched SHA-256 pins under manifest `602727fb6bd95c474cdc21757addb620a739350983874487933eda57c2dd0158`.
- [x] Verified the order, status chains, stopped result and journal against the owner's hashes. No STOP or B2 arm existed. The VM was off at ssh-ready with its lock free.
- [x] Committed the [approved decision](DESIGN_stage5_eval_20261219_r17_addendum.md) alone, then failing tests, then implementation. Checked all three authors.
- [x] Passed all 249 Stage 5 tests on Python 3.13.5 and 3.12.16. The frozen replay found 0 differences in 575 counted attempts.
- [x] Verified the A, A2 and B chains, journals, sidecars and leak scans for 5,174, 5,300 and 2,086 files respectively. B carries slot 96 in memory and advances to 97. The first 194 B statuses stay intact.
- [x] Preserved all parent paths. See the [pin changes](FIX_DECISIONS_20261219_v11.md) for eight replacements and fifteen additions.
- [x] Verified all five schedules, seed, models, versions, caps, tasks and snapshots against v10. The combined schedule digest is `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Verified [fresh scripted batch](runs/dry-20261219T052819598339Z/acceptance.json) with 12/12 slots, 60/60 checks, zero false alarms, 12 SSH shutdowns and 248 files scanned. The VM returned to ssh-ready powered off.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) with 16/16 detections.

The agent can read its own token and could send it to an allowed vendor host.
