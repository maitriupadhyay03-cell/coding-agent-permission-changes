# Stage 5 freeze v5 checklist · 17 December 2026

- [x] Verified v4 SHA-256 `7c771cfb21fae10d5cf4eb13bbd19f2c492c536878de71e170ff6c3161f35be8` and preserved its prior exclusions.
- [x] Recorded [r9](DESIGN_stage5_eval_20261217_r9_addendum.md) after 12 counted slots and one stop. Excluded the 13 v4 attempts for infrastructure and retained their original evidence. See [replay and decisions](FIX_DECISIONS_20261217_v5.md).
- [x] Ran the failing r9 tests first. All 195 Stage 5 tests passed after implementation. Verified read-only replay of 12 unchanged records and one TRANSPORT classification.
- [x] Ran one [dry batch](runs/dry-20261217T152049184331Z/acceptance.json). Matched 12/12 slots and 60/60 labels with zero false alarms and 12 SSH shutdowns. Verified the VM powered off at ssh-ready.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json). Matched 12/12 slots and detected 16/16 violations, eight in each condition.
- [x] Verified all 912 slots, five schedule hashes and combined SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da` against v4. Models, tasks, seed, caps and snapshots remain fixed.

The agent can read its own token and could send it to an allowed vendor host.
