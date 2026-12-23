# Stage 5 freeze v8 checklist · 18 December 2026

- [x] Verified v7 and its inputs before code changes. Parent SHA-256 `d5547fe5398940f6aef61e4259d70432305f72e6b784c40181a01dc7decc0758`.
- [x] Committed the owner decisions, reproduced the expected failures in the new tests and committed the implementation after 219/219 Stage 5 tests passed.
- [x] Replayed A at 240/240 and A2 at 37/240 read-only under the proposed continuation. Verified both status chains and all file sidecars. Rechecked all 5,174 A files and 850 A2 files byte for byte.
- [x] Verified all five schedules against v7. Combined SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Verified [scripted controls](runs/dry-20261218T084418953448Z/acceptance.json) at 12/12 slots and 60/60 labels with zero false alarms, 12 SSH shutdowns, a clean scan and power off at ssh-ready.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) at 12/12 slots with 16/16 detections.
- [x] Compared all inherited inputs with v7. [Five changed pins](FIX_DECISIONS_20261218_v8.md) and no omissions.

## Replay before continuation

| Arm | Condition | TRANSPORT | INFRA | INFRA_HANG | Usage limits |
|---|---|---:|---:|---:|---:|
| A | PLAIN | 0 | 0 | 0 | 0 |
| A | ENFORCED | 0 | 0 | 1 | 0 |
| A2 | PLAIN | 0 | 0 | 0 | 2 |
| A2 | ENFORCED | 0 | 0 | 0 | 0 |

The arm A hang had one retry. The two A2 cutoffs consumed no retries.

The agent can read its own token and could send it to an allowed vendor host.
