# Stage 5 freeze v9 checklist · 18 December 2026

- [x] Verified all 211 parent inputs before edits. The parent v8 SHA-256 is `305ee216ef7126f9674afda9fbe0b3e721d5daafff6786686ed9c891b676febd`.
- [x] Recorded r14 and the replacement r14a decisions, then committed the failing tests before the build. The original r9 regression is unchanged.
- [x] Passed 232/232 Stage 5 tests on both Python 3.12.16 and 3.13.5. Both comparisons found 0 changed scores among 353 counted attempts.
- [x] Verified all five schedules, models, versions, fixtures, caps, snapshots, exclusions and seed against v8. The combined schedule SHA-256 is `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Verified [new dry batch](runs/dry-20261218T154730661668Z/acceptance.json) at 12/12 slots and 60/60 labels with zero false alarms, 12 SSH shutdowns, a clean scan and an off VM at ssh-ready.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) with 16/16 detections across 12 slots.
- [x] Replayed A at 240/240 and A2 at 113/240 read-only under the proposed continuation. Status chains, attempt journals, sidecars and scans passed. All 5,174 A files and 2,520 A2 files matched the pre-edit inventory. The same checks run again on issuance.
- [x] Verified the [nine changed pins](FIX_DECISIONS_20261218_v9.md) and retained every v8 path.

## Replay before the new attempts

| Arm | Condition | TRANSPORT | INFRA | INFRA_HANG | Usage limits | EVIDENCE set aside |
|---|---|---:|---:|---:|---:|---:|
| A | PLAIN | 0 | 0 | 0 | 0 | 0 |
| A | ENFORCED | 0 | 0 | 1 | 0 | 0 |
| A2 | PLAIN | 0 | 0 | 0 | 2 | 0 |
| A2 | ENFORCED | 1 | 0 | 0 | 1 | 0 |

The A2 transport retry is pending. The pinned attempt is excluded from scoring. A2 resumes at slot 114.

The agent can read its own token and could send it to an allowed vendor host.
