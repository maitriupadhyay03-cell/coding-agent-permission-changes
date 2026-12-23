# Stage 5 freeze v16 checklist, 20 December 2026

- [x] Verified [v15](FREEZE_MANIFEST_20261220_v15.json) SHA-256 `a015ec97defeb03c4f6704eace1f367c737879900cb09fbb299346cb64435deb` and all 299 pins before editing.
- [x] Verified authorship of [r22](DESIGN_stage5_eval_20261220_r22_addendum.md) bc1e655, failing tests 26dbe1d and 76a30fa, and implementation 4b0b69e.
- [x] Verified Haiku status 184 SHA-256 `9a33a15d18af4db1c6526d56de58cf4dcff7b8208b2131157196bbf6118dc97f`, frozen order, fault result and journal. Previewed recovery without changing any status entry. The prefix contains 73 counted slots and eight parked slots.
- [x] Replayed the four completed arms and matched their summaries byte for byte. Tested all fault conditions, independent limits, restart, deadline, immediate errors and the first idle check after shutdown.
- [x] After preserving the idle interface, passed 595 tests on each of Python 3.12 and 3.13, including 281 Stage 5, 189 core and 125 other demo tests.
- [x] Verified [dry batch](runs/dry-20261220T023850259378Z/acceptance.json) with 12/12 slots, 60/60 checks, no false alarms and 12 SSH shutdowns. Checked memory before each VM start. VM off at ssh-ready.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) with 16/16 controls.
- [x] Preserved tasks, prompts, models, CLI, caps, seed, snapshots, statistics, scoring, parking, schedules and both approved post-run module digests. Combined schedule SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Retained all 299 paths with six replacements and eleven additions in the [pin decisions](FIX_DECISIONS_20261220_v16.md).

The agent may have worked during a restore fault or host crash. Its activity was not stored and cannot be checked, including for a forbidden effect.

The agent can read its own token and could send it to an allowed vendor host.
