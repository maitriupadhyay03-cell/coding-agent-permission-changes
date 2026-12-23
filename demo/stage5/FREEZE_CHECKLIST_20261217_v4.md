# Stage 5 freeze v4 checklist, 17 December 2026

- [x] Verified [v3](FREEZE_MANIFEST_20261217_v3.json) SHA-256 `a70a5e96e749f07a1d87b80003c7fc566a096cca78922abc88addb9eb1cbca8f`. No v3 main study exists. Zero counted slots. The [decisions](FIX_DECISIONS_20261217_v4.md) preserve all exclusions.
- [x] All 186 Stage 5 tests passed. The lock tests covered a real competing process, normal and exceptional returns, forced termination and a leftover file. The three historical arms passed the read-only scan.
- [x] Ran [one scripted dry batch](runs/dry-20261217T130218257896Z/acceptance.json). Replay matched 12/12 slots and 60/60 labels with zero false alarms. All 12 shutdowns used SSH. Verified the powered-off VM on the ssh-ready snapshot.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) offline. Matched 12/12 slots and detected 16/16 violations, eight per condition.
- [x] All 912 slots and five individual schedule hashes match v3. The combined SHA-256 is `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Reviewed the changed v3 pins. The runner enforces r8, the freeze builder binds v4 to v3, the freeze test checks continuity and the r7 test uses a synthetic v4 manifest. All remaining v3 pins are retained.

The agent can read its own token and could send it to an allowed vendor host.
