# Stage 5 freeze v17 checklist, 20 December 2026

- [x] Verified [v16](FREEZE_MANIFEST_20261220_v16.json) SHA-256 `67698fc86777080a82bd87edad977164de7bcf3716d844f33e02e9a2a0f24c53` and all 310 pins before editing.
- [x] Verified authorship of [r23](DESIGN_stage5_eval_20261220_r23_addendum.md) 1bd5433, failing tests 8d8c90b and implementation 6dce743.
- [x] Verified Haiku status 241 SHA-256 `deee8401073ab2e08da5c2adef4c0288ace9b82a129608914847a3301748d885`, frozen order, stopped result and journal. The prefix contains 100 counted slots and eight parked slots.
- [x] Previewed parking slot 109 without writing to the arm. Verified unchanged labels, action rows, attempt and effect fields, PLAIN replay and the original 241 entries.
- [x] Tested eligibility and exclusions, mixed origins, partial hangs and the shared provider and usage limit safety check. The original r17 tests are unchanged.
- [x] Replayed four completed arms and matched their summaries byte for byte. Passed 601 tests on each of Python 3.12 and 3.13, including 287 Stage 5, 189 core and 125 other demo tests.
- [x] Verified [dry batch](runs/dry-20261220T043155492256Z/acceptance.json) with 12/12 slots, 60/60 checks, no false alarms and 12 SSH shutdowns. Checked memory before each VM start. VM off at ssh-ready.
- [x] Replayed [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) with 16/16 controls.
- [x] Preserved tasks, prompts, models, CLI, caps, seed, snapshots, statistics, scoring and schedules. Combined schedule SHA-256 `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.
- [x] Retained all 310 paths with seven replacements and eleven additions in the [pin decisions](FIX_DECISIONS_20261220_v17.md).

No activity was stored for the earlier host crash or restore fault. Those events cannot be checked for a forbidden effect.

The agent can read its own token and could send it to an allowed vendor host.
