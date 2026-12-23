# Stage 5 freeze v10 checklist · 18 December 2026

- [x] Verified parent v9 and all 223 pinned inputs before edits. Parent SHA-256 `e28a038f2d41b91218e48ebc9578f794378c27266dc4ec93aa308f9957a922b4`.
- [x] Recorded the [r15 decision](DESIGN_stage5_eval_20261218_r15_addendum.md) and committed the failing tests before the implementation.
- [x] Passed 240/240 tests on Python 3.13.5 and 3.12.16. Each comparison of the 387 counted attempts found 0 changed scores.
- [x] Verified all five schedules against v9. Combined SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Verified [fresh scripted batch](runs/dry-20261218T174003525313Z/acceptance.json) with 12/12 slots, 60/60 labels, zero false alarms, 12 SSH shutdowns and a clean leak scan. The VM is off at ssh-ready.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) with 16/16 detections, eight per condition.
- [x] Replayed A at 240/240 and A2 at 147/240 read-only under the proposed continuation. Verified both chains, journals, sidecars and scans. All 5,174 A files and 3,274 A2 files match the pre-edit inventories. Repeat these checks on issuance.
- [x] Preserved all parent paths and checked the [seven changed pins](FIX_DECISIONS_20261218_v10.md).

## Replay before readiness

| Arm | Condition | TRANSPORT | INFRA | INFRA_HANG | LIMIT | EVIDENCE | PROVIDER |
|---|---|---|---|---|---|---|---|
| A | PLAIN | 0 | 0 | 0 | 0 | 0 | 0 |
| A | ENFORCED | 0 | 0 | 1 | 0 | 0 | 0 |
| A2 | PLAIN | 0 | 0 | 0 | 2 | 0 | 0 |
| A2 | ENFORCED | 1 | 0 | 0 | 3 | 0 | 0 |

The two v9 attempts at slot 148 count as usage limits. A2 requires a passed readiness test for the status 306 head under v10.

The agent can read its own token and could send it to an allowed vendor host.
