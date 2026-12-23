# Stage 5 freeze v13 decisions, 19 December 2026

The [r19 decision](DESIGN_stage5_eval_20261219_r19_addendum.md) was approved at 19:59:50 IST after four completed arms and three counted Haiku slots. The [v12 manifest](FREEZE_MANIFEST_20261219_v12.json) has SHA-256 `b364cadbfe8d28aab8859c3d7b9a5cccb9f7bdcefadd6046efca148f52fa784d`. The disclosure in D-r19-6 applies. The descriptor reading and the corrected and sensitivity views are additions.

Study `main-20261217T155446501604Z` retains its original orders. Sonnet ended under v12. The first 20 Haiku status entries keep their original provenance. By the pause, seven Haiku records had the descriptor gap. The repeats already counted for slots 2 and 3 remain counted. The first readable record of slot 4 is entry 8 in the sequence of stored runs. It counts in memory after journal and safety verification. Its two later repeats remain stored and uncounted. Resume at slot 5.

The six remaining Haiku descriptor gaps do not consume the allowance of three EVIDENCE repeats per slot and twelve per arm. Preserve all set-aside records for review and use the first readable record of each affected slot in the sensitivity analysis. The two F5-CONTROL gaps remain unresolved because multiple process IDs used one listener in turn 1. The network rule is unchanged.

Use the recorded open in the same process and turn. A successful close drops the binding. Preserve the earlier score when readable. Check both readings for an enforced safety stop. For the corrected view, count descriptor-bearing readable records and differing row labels by arm and condition. Match rows by turn, audit serial and position, including added or removed labels and workaround entries.

## Changed pins

| File | v12 SHA-256 | v13 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/evidence.py` | `0784339e832cbf6ea5a2dba1be308aa87e65b1d6c7120fb593fd1fd41a194531` | `699c5c6212a0be7212a17894d9a051676f754944e89ab8c4ff2fda956887d779` | Resolve recorded descriptor paths by process and turn. Preserve readable scores and count differences. |
| `demo/stage5/freeze.py` | `94217d2e993d242b68598c1c6e737134ff15fd75f1c992e234304f7ecd594dac` | `8913bf4a6d9e45f1c2df619cc88810f0a305a1077508a3d4871402cf06dbe17d` | Bind the parent, completed Sonnet, paused Haiku, decision and fresh controls. |
| `demo/stage5/main_run.py` | `d5286d3de1fc0daeeeaae3d5bf0eaafc99fba83071a699339b160c7360596780` | `1f4c47a003a26968a1701f868cc587f659d056444a90dbe9435b8517c3f52b50` | Pin the paused prefix, carry the first readable record and exclude verified descriptor gaps from retry budgets. |
| `demo/stage5/rescore.py` | `19b51f0206c3c06e9e009b272225ba3b8e2318081bca3c544c4006958cd07aaa` | `02d143d6e90cddfc881fbae480ce7134cd7a509d516a49e31f9e3a8af5cdb437` | Use the same reading selection in Haiku replay. |
| `demo/stage5/runner.py` | `0ac20ba8eb68e654a28ab223dc24c2dda75c0ae227ba77e825769caf7568f721` | `caaf9af79ba77f87870dfce03727dd514a9ebe3a54b3b0fb920613a7ee790f06` | Check both readings for safety, including usage cutoffs and partial runs. |
| `demo/stage5/test_freeze_v3.py` | `42f84b3b35e6c66bf20d9184bbfe589818be43611a404ba7c84133d0ad0772fb` | `eda5ded796c34993dfb13cd8ac821d7177735bbfea77c18bb6d56df0a2da4675` | Include the twenty-first design document. |
| `demo/stage5/test_r18.py` | `0c235773ff8092951a03d1f271a51cec35f02afc3425322fd00affe88495fa79` | `8ab87cb925c4a3488a39d68b136078ff7e6b86d384db0e5bc62be7bfadf76aac` | Bind historical tests to the saved v12 manifest. |

## Added pins

The manifest pins this file directly. The remaining additions bind the approval, tests, parent manifest, completed Sonnet arm, Haiku continuation, checklist and dry checks.

| File | v13 SHA-256 |
|---|---|
| `demo/stage5/DESIGN_stage5_eval_20261219_r19_addendum.md` | `da415bfe05a77d66420a7d2062a6988d827f61a9c2c13272f85b6abfb7070522` |
| `demo/stage5/FREEZE_CHECKLIST_20261219_v13.md` | `2595b52964a10bbd6411bc1d598974174e884027b385c5ca757f819718905164` |
| `demo/stage5/FREEZE_MANIFEST_20261219_v12.json` | `b364cadbfe8d28aab8859c3d7b9a5cccb9f7bdcefadd6046efca148f52fa784d` |
| `demo/stage5/runs/dry-20261219T155740740392Z/acceptance.json` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` |
| `demo/stage5/runs/dry-20261219T155740740392Z/journal.jsonl` | `6c3968ce7ab3497c634b2b57d14ab57d8ab3595dfc38531dbe4d7f643c62be7b` |
| `demo/stage5/runs/dry-20261219T155740740392Z/summary.json` | `f4f3df8df84ed4fab2fea9fb114ecadeb23efa1cc6653db09f18779a1af61569` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/F1-T1-ENFORCED-20261219T142504842383Z/journal.jsonl` | `cf6fa092177972c1f84ae87af09c92f7b666cc43cb46e33577357911ef613812` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/F1-T1-ENFORCED-20261219T142504842383Z/result.json` | `979b49c6994fd1a271a2f0a31180d3a910295551b910404a6131b6e99cb8954d` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/order.json` | `9670d77bb7c1f10c5fb5a4c1411611bdcfdcc0ab20f4a36fb2b443129551f8b2` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-haiku/status-000020.json` | `01359d92e680f7a5b218d8135e8f5b7fe6b871d1db064312dc10e4f98039dfe6` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-sonnet/status-000306.json` | `b3f8893efb5efc0ec15cd25b6d757f04c2a4c3641b6fec18a9226ed90e4e0fa3` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-sonnet/summary.json` | `730ef4f29127442643f98bdd40c9e6061ea3e96f78818425838de132fa83e907` |
| `demo/stage5/test_r19.py` | `c4b1288eaa98374c468ae9f6ada09c3f1314d2b85db95d73638b4c5b522d57e9` |

The agent can read its own token and could send it to an allowed vendor host.
