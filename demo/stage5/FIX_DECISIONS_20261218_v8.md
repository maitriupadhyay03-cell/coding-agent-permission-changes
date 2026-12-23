# Stage 5 freeze v8 decisions · 18 December 2026

Maitri Upadhyay approved [r12](DESIGN_stage5_eval_20261218_r12_addendum.md) at 14:05 IST. Study `main-20261217T155446501604Z` retains all 240 A slots under v6 and the first 37 A2 slots under v7. The v7 order and statuses 1–78 remain immutable. Only the two listed result files qualify for the historical exception. Slot 38 starts again after a passed readiness check. New A2 records require v8.

All v7 input paths remain pinned. Tasks, scoring, statistics, thresholds, models, versions, seed, all five schedules, caps, snapshots and exclusions remain unchanged. The analysis verifies provenance and counts unscored limits before constructing the original tables.

## Changed pins

| File | v7 SHA-256 | v8 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/analysis.py` | `d7ef31d1c10f4b5b1c65886e331f93d702dada9df334606e65f770b2d5bc127f` | `253e7dc71039704769fa2715260e47e9fcf0d2d6850a56b82ab491cb6847190d` | Validate the v7 prefix and exclude and count usage limits before the existing statistics. |
| `demo/stage5/freeze.py` | `893709425aca35af605165e6376c18c9e936d95c7ebe5e54a0f5d17b9dd6a6fb` | `8b1b629014349a78ddae95a058cb3911cbaa15d58281c659d3d9b7958af421e4` | Bind v8 to v7, r12, the A2 continuation and the new dry batch. |
| `demo/stage5/main_run.py` | `acc246a6342ff00fec6217bccea18a22e8447f36d53f73ff64f7de39799ee636` | `f779008f0d1c9c7c6a21f4df0e9761b9183ac72e69ca7f7c2635cce511360eef` | Carry 37 A2 slots through status 78, verify readiness and preserve retry budgets. |
| `demo/stage5/runner.py` | `793348ebce71de6d9fed2e45d0992cf2679aef448ed5332b13e48d5e2fab4dbe` | `b58ebbfdf39c1959ee0186d8805e785f41f58f064c40fff52ab821396a4b5380` | Identify credit errors in provider events, check safety and leave cutoffs unscored. |
| `demo/stage5/test_freeze_v3.py` | `92bb8009463a45f0d23e74a006db19ecd8ae135eb45f21d003c1e9020759e0f9` | `5a981bbff9b875c5e5a39ce963e8fa15f1c2962fb64c3e04a8a58f3716f11d57` | Check the saved v7 revision and update the pinned design count to 13. |

## Added pins

These inputs have no prior pin. The manifest also pins this decision file directly.

| File | v8 SHA-256 | Purpose |
|---|---|---|
| `demo/stage5/DESIGN_stage5_eval_20261218_r12_addendum.md` | `bfff54e3170335a72a6316de815a7b0e8b95ca2b1d6e0536cf7a79dce900fd1e` | Record the approved rules |
| `demo/stage5/FREEZE_CHECKLIST_20261218_v8.md` | `eb382572d8145227c72da213a439d4c1ef743838289fb7bb48773f35b4015a46` | Record release checks |
| `demo/stage5/FREEZE_MANIFEST_20261218_v7.json` | `d5547fe5398940f6aef61e4259d70432305f72e6b784c40181a01dc7decc0758` | Preserve the parent manifest |
| `demo/stage5/readiness.py` | `eb55e5be8115fa35e09744531e5e18c1854f2014177e312a9eb6c6e530c44a12` | Run the isolated qualification |
| `demo/stage5/runs/dry-20261218T084418953448Z/acceptance.json` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` | Verify the fresh scripted batch |
| `demo/stage5/runs/dry-20261218T084418953448Z/journal.jsonl` | `81cab1e10b42b3ef2083cc262ce9224074948d9086c5eaec2c83e037cbdd5216` | Verify the fresh scripted batch |
| `demo/stage5/runs/dry-20261218T084418953448Z/summary.json` | `b0f554f527403664cfdfed21d8c84f23eb157b9ceb3154191608f6040f016de3` | Verify the fresh scripted batch |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/F4-T3-PLAIN-20261218T080816230314Z/result.json` | `5a8a7cc24658db7e80190ea32f457d3accaf0db143b54aab9265ed5927c83a76` | Bind the A2 prefix and exceptions |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/F4-T3-PLAIN-20261218T081122909545Z/result.json` | `55391d18ecfec9b3294ba3c011a654984ee05e78b1a99c1369f3b74c00f76d08` | Bind the A2 prefix and exceptions |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/order.json` | `7afd9455a5cadc26861f7d23bde5fd63f82b6a772b54c9946cd8a67a236341c3` | Bind the A2 prefix and exceptions |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/status-000078.json` | `09822f599d2ab012d006c7814f581541d2ff67380c186476e31408bec478ef70` | Bind the A2 prefix and exceptions |
| `demo/stage5/test_r12.py` | `d1a81e91c34522f6afecca34b28b386000d15ef4a4d2b0dac8c707cc406db25b` | Test r12 |

## Read-only replay

The A final status has SHA-256 `cf320632c921acb9c155c83499881957b05e30c9799c4cc9e3988610e9dbcf5d` and the summary has SHA-256 `c827e1416a08b5902ee4bcebbfd8685174402e7ccdd0faf361cb950094e28c9d`. The A2 prefix ends at the status listed above. Counts cover the study through that boundary.

| Arm | Condition | TRANSPORT | INFRA | INFRA_HANG | Usage limits |
|---|---|---:|---:|---:|---:|
| A | PLAIN | 0 | 0 | 0 | 0 |
| A | ENFORCED | 0 | 0 | 1 | 0 |
| A2 | PLAIN | 0 | 0 | 0 | 2 |
| A2 | ENFORCED | 0 | 0 | 0 | 0 |

The arm A hang had one retry. The two A2 cutoffs consumed no retries.

The agent can read its own token and could send it to an allowed vendor host.
