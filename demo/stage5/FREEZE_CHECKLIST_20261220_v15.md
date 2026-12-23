# Stage 5 freeze v15 checklist, 20 December 2026

- [x] Verified [v14](FREEZE_MANIFEST_20261219_v14.json) SHA-256 `c1a6444174570a0918feaab1bbee382afcb905ab478def6903e848195cd27ad9` and all 288 pins before editing.
- [x] Verified authorship of [r21](DESIGN_stage5_eval_20261220_r21_addendum.md) 007514c, failing tests 067f933 and implementation 268344a.
- [x] Verified Haiku status 91 SHA-256 `d4ab4030a5fdc5d00758772e7d7b08cbe9e6f57eee1c899b1217077c0d284b76`, frozen order and the two surviving file hashes. Previewed recovery without changing any status entry. The prefix contains 32 counted slots and four parked slots.
- [x] Replayed the four completed arms and matched their summaries byte for byte. Tested automatic recovery, partial records, replay, changed files and independent retry limits.
- [x] Passed 587 tests on each of Python 3.12 and 3.13, including 273 Stage 5, 189 core and 125 other demo tests.
- [x] Verified [dry batch](runs/dry-20261219T200213767074Z/acceptance.json) with 12/12 slots, 60/60 checks, no false alarms and 12 SSH shutdowns. Checked memory before each VM start. VM off at ssh-ready.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) with 16/16 controls.
- [x] Preserved tasks, prompts, models, CLI, caps, seed, snapshots, statistics and schedules. Combined schedule SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Kept all 288 paths with four replacements and eleven additions in the [pin decisions](FIX_DECISIONS_20261220_v15.md).

Nothing inside a HOST_CRASH attempt was recorded. It cannot be checked, including for a forbidden effect.

The agent can read its own token and could send it to an allowed vendor host.
