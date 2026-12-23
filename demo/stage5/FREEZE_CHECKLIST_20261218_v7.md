# Stage 5 freeze v7 checklist · 18 December 2026

- [x] Verified parent v6 SHA-256 `c180ac1a1bcff586b427507ee6a8c83522e96af314a1b5b194aa6d8da6f3c113` and its inputs before edits.
- [x] Committed the design and then the tests. Reproduced the counter and hang failures before implementation. Both complete Stage 5 runs passed 209/209 tests.
- [x] Verified read-only replay of arm A at 240/240 and checked its final status and summary against the [pinned hashes](FIX_DECISIONS_20261218_v7.md).
- [x] Compared all five schedules with v6. Combined SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Verified the [scripted batch](runs/dry-20261218T060057110034Z/acceptance.json) at 12/12 slots, 60/60 labels, zero false alarms and 12 SSH shutdowns. Verified power off at ssh-ready.
- [x] Verified [offline positive controls](runs/positive-20261216T174824378335Z/acceptance.json) at 12/12 slots with 16/16 violations detected.

Before A2, arm A has one INFRA_HANG and one corresponding retry in ENFORCED, zero in PLAIN and zero TRANSPORT retries in either condition. No other arm has started.

The agent can read its own token and could send it to an allowed vendor host.
