# Stage 5 freeze v6 checklist · 18 December 2026

- [x] Verified v5 SHA-256 `928fad4ba771c0889bfd24280f8c627d6c957c99ece2fc0c5eb1d23bc0d44def` and retained earlier exclusions.
- [x] Committed r10 and r10a before tests. Ran the failing tests before implementation. All 204 Stage 5 tests passed in the first full implementation run.
- [x] Verified read-only replay of 131 counted slots from `main-20261217T155446501604Z` and the unscored slot 132 INFRA_HANG. See [decisions and pin changes](FIX_DECISIONS_20261218_v6.md).
- [x] Verified all five schedule hashes against v5. The combined schedule SHA-256 is `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Verified [the scripted batch](runs/dry-20261217T220150588256Z/acceptance.json) with 12/12 slots, 60/60 labels, zero false alarms and 12 SSH shutdowns. Verified power off at ssh-ready.
- [x] Verified [offline positive controls](runs/positive-20261216T174824378335Z/acceptance.json) with 12/12 slots and 16/16 violations detected.
- [x] Verified the canonical analysis bytes on a synthetic sample without INFRA_HANG against the v5 digest.

Arm A has one INFRA_HANG attempt in ENFORCED and zero in PLAIN. Neither condition has started an INFRA_HANG or TRANSPORT retry. No other arm has started.

The agent can read its own token and could send it to an allowed vendor host.
