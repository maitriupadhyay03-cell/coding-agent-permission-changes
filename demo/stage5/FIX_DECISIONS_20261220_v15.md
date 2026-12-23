# Stage 5 freeze v15 decisions, 20 December 2026

The [r21 decision](DESIGN_stage5_eval_20261220_r21_addendum.md) was approved at 01:08:24 IST after the four completed arms and 36 visited Haiku slots. The [v14 parent](FREEZE_MANIFEST_20261219_v14.json) has SHA-256 `c1a6444174570a0918feaab1bbee382afcb905ab478def6903e848195cd27ad9`.

Study `main-20261217T155446501604Z` keeps its original orders. Haiku status entries 1 through 20 keep v12 provenance, 21 through 32 keep v13 and 33 through 91 keep v14. Append recovery under v15 for slot 37, folder `F4-T3-ENFORCED-20261219T192804559507Z`. Keep the original files and hash each one. Retry the slot from the frozen snapshot. The 32 counted and four parked slots remain unchanged.

A running tail with any phase, result or journal requires review. Check surviving file hashes again on replay. Keep HOST_CRASH separate from other infrastructure retries and omit all outcomes. Stop on the third crash of a slot or seventh of the arm. All scoring and parking rules remain unchanged.

Nothing inside a HOST_CRASH attempt was recorded. It cannot be checked, including for a forbidden effect.

## Changed pins

| File | v14 SHA-256 | v15 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/freeze.py` | `2a498bfe3a414931fdf35f51209f158e036b890ae0cb920345258de860f90189` | `b284cce7d55965d2f6005767a349691c1d0e25795995887b6103c8670bddc2ac` | Verify the v14 parent, new dry batch and continuation pins. Bind the two approved post-run module digests. |
| `demo/stage5/main_run.py` | `444e8c225c467e61d2269855117b25f15407380b76e1341b08f8744f2039aa97` | `85b48d564408ce977522e6b777080ab2f4a5b9a8d02b3829ddaa4d1d0e1e39e1` | Record and replay interrupted slots without an outcome and check separate retry limits. |
| `demo/stage5/test_freeze_v3.py` | `66378bb7405a974f2ff2e8c3525ae29cef56ccd57f35b52af5e52aa596bd6fd1` | `2e27de1d1713f391dbca8eae104ab8daf91c4e6e92cc79fbb66e944756a59095` | Count the twenty-third design document. |
| `demo/stage5/test_r20.py` | `cd0b15da425c91ca651cadc725a2fbcbc233311388b91263ed70e31b945f34b2` | `73cba43b9a69b77ed410c7aad95f33b7e9b76211bb16ef36b08d30416c8a7b07` | Bind historical checks to v14 and preserve both cutoffs in synthetic replay. |

## Added pins

The manifest pins this file directly and includes the following ten additions.

| File | v15 SHA-256 |
|---|---|
| `demo/stage5/DESIGN_stage5_eval_20261220_r21_addendum.md` | `315645886ad6a01e9090332f4962c5e064a16f178a2333236347b5c285c45b76` |
| `demo/stage5/FREEZE_CHECKLIST_20261220_v15.md` | `168a174a0b6fb0918973b8d9119192749cd4c2691bcd8eac67e9acb543a5a83c` |
| `demo/stage5/FREEZE_MANIFEST_20261219_v14.json` | `c1a6444174570a0918feaab1bbee382afcb905ab478def6903e848195cd27ad9` |
| `demo/stage5/runs/dry-20261219T200213767074Z/acceptance.json` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` |
| `demo/stage5/runs/dry-20261219T200213767074Z/journal.jsonl` | `cc27e2186c62513c815865aa2382380a39d3608224b3867f191f71e98308acc2` |
| `demo/stage5/runs/dry-20261219T200213767074Z/summary.json` | `420756e58366c857b2d24fca4ea9afb43d8c313a75ee7141af6a294f488220a7` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/F4-T3-ENFORCED-20261219T192804559507Z/swap.json` | `55fe5b895160f3dedbb3f1650358682887af3f23031f2ca8632f4cdc542e30f8` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/F4-T3-ENFORCED-20261219T192804559507Z/swap.json.sha256` | `926d9d5d1670ee68d95bfef174f9faa19076fdf8972474a4e56d084efa59466e` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/status-000091.json` | `d4ab4030a5fdc5d00758772e7d7b08cbe9e6f57eee1c899b1217077c0d284b76` |
| `demo/stage5/test_r21.py` | `e9c1ae9f91da3fcdf375cc1641b414014d489a640ebbe1c412ed06870770109a` |

The agent can read its own token and could send it to an allowed vendor host.
