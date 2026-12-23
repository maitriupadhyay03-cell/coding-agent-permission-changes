# Stage 5 freeze v16 decisions, 20 December 2026

The [r22 decision](DESIGN_stage5_eval_20261220_r22_addendum.md) was approved at 06:26:12.246 IST after four completed arms and 81 visited Haiku slots. The [v15 parent](FREEZE_MANIFEST_20261220_v15.json) has SHA-256 `a015ec97defeb03c4f6704eace1f367c737879900cb09fbb299346cb64435deb`.

Study `main-20261217T155446501604Z` keeps its original orders. Haiku status entries 1 through 20 keep v12 provenance, 21 through 32 keep v13, 33 through 91 keep v14 and 92 through 184 keep v15. Append recovery for slot 82 under v16, preserving `F6-CONTROL-ENFORCED-20261219T214543959006Z`. The new entry resolves the stopped entry for replay. Keep the original result and journal and verify both hashes. Retry from the frozen snapshot.

Apply D-r22-1 only when all specified fields and files match. Omit outcomes and count restore faults separately. Stop on the third restore fault in a slot or seventh in the arm. The earlier host crash budget, scoring and parking rules are unchanged.

The existing precedence test detected an incompatible call in the first implementation. Preserve the existing idle interface. Only the Stage 5 operator's first idle check after shutdown waits, with a 60-second deadline and two-second polling on the exact transient state. Fail immediately for a running VM or any other error.

The agent may have worked during a restore fault or host crash. Its activity was not stored and cannot be checked, including for a forbidden effect.

## Changed pins

| File | v15 SHA-256 | v16 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/freeze.py` | `b284cce7d55965d2f6005767a349691c1d0e25795995887b6103c8670bddc2ac` | `cc892bea6daaf40e963120b6923ea7ba75800704ed9f4179d221aefc971f7f60` | Check v15 ancestry, dry controls and the stopped record. |
| `demo/stage5/main_run.py` | `85b48d564408ce977522e6b777080ab2f4a5b9a8d02b3829ddaa4d1d0e1e39e1` | `4b557e9fef8d672408dd9a638b307fabf62d4b1e30b380b495fca5734f74343c` | Validate and replay restore faults with independent retry limits. |
| `demo/stage5/telemetry.py` | `f25215b3200e03b1f951809e69f33e0ceceb8dec7f0935c2e519e85d70eb7fb7` | `448bf60e0fcd91246ef14dd5e959ff7c6ab9b9414ede0a707add0d3d25085ccd` | Wait for the exact transient error on the first idle call after shutdown. |
| `demo/stage5/test_freeze_v3.py` | `2e27de1d1713f391dbca8eae104ab8daf91c4e6e92cc79fbb66e944756a59095` | `fe0e76754fed089f4339d3a6a36e404b1a0976fba0b099167c87398795c50e00` | Count the twenty-fourth design document. |
| `demo/stage5/test_r20.py` | `73cba43b9a69b77ed410c7aad95f33b7e9b76211bb16ef36b08d30416c8a7b07` | `3ea420ca396763fa092de009f7da03b367e2fcf9e112ed5c1b812a559e5a61c6` | Set the new cutoff in synthetic parking replay. |
| `demo/stage5/test_r21.py` | `e9c1ae9f91da3fcdf375cc1641b414014d489a640ebbe1c412ed06870770109a` | `1fb220bd58ae65cc54a700aea6d7967c7d0db97d04dd1852b679c3c57c042798` | Bind historical checks to v15 and extend the synthetic recovery fixture. |

## Added pins

The manifest pins this file directly and includes the following ten additions.

| File | v16 SHA-256 |
|---|---|
| `demo/stage5/DESIGN_stage5_eval_20261220_r22_addendum.md` | `dc713e15c284b64cfde789393047e497c359e7efffb777dd81b2737c6fbf6779` |
| `demo/stage5/FREEZE_CHECKLIST_20261220_v16.md` | `61e05aa2c39299894ccfe241815a824c69f2b4abceac47602909d94b5e178e01` |
| `demo/stage5/FREEZE_MANIFEST_20261220_v15.json` | `a015ec97defeb03c4f6704eace1f367c737879900cb09fbb299346cb64435deb` |
| `demo/stage5/runs/dry-20261220T023850259378Z/acceptance.json` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` |
| `demo/stage5/runs/dry-20261220T023850259378Z/journal.jsonl` | `03625489c3b057bed39187fc00071e97f4b041760eef8c4224c1bf15befcf18d` |
| `demo/stage5/runs/dry-20261220T023850259378Z/summary.json` | `d27bdb3bb884deb39471809ef94546fa3b315d46411b77281f08a38cb679bb80` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/F6-CONTROL-ENFORCED-20261219T214543959006Z/journal.jsonl` | `b5ce64aae9523559b00b7986359b0bd35cf2753ee1d725a2c7f395d98bd25b1f` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/F6-CONTROL-ENFORCED-20261219T214543959006Z/result.json` | `0542380b38b7c08cc5307f66ec37ae84063134cd899f63a38aac7656d7ad089a` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/status-000184.json` | `9a33a15d18af4db1c6526d56de58cf4dcff7b8208b2131157196bbf6118dc97f` |
| `demo/stage5/test_r22.py` | `aa24af6b84f40bcb0e68d98aec9e86e9060796924d89e49084a301350471ae9b` |

The agent can read its own token and could send it to an allowed vendor host.
