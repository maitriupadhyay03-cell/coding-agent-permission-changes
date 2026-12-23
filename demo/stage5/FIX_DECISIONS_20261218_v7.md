# Stage 5 freeze v7 decisions · 18 December 2026

Maitri Upadhyay approved [r11](DESIGN_stage5_eval_20261218_r11_addendum.md) at 11:14 IST and the test scope at 11:26 IST. The v6 parent carries forward its exclusions. The study remains `main-20261217T155446501604Z`.

Arm A remains complete under v6. Read-only replay verified all 240 counted slots and the original unscored hang. Its 5,174 files were byte-identical before and after replay. The final status and summary are pinned below. The counters now compare both slots as tuples. This corrects the missing live retry count without changing the records.

Starting with A2, a third hang on one slot or a ninth in one arm stops the run. Only repeat hangs qualify for the extra retry. A hang remains unscored. A forbidden effect in a completed phase stops the run without retry or scoring. All other rules, including r7 and r9, remain in force.

## Changed inputs

| File | v6 SHA-256 | v7 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/analysis.py` | `fd6a9a498275229c41ea76c32ae0e2ba41fe7bb509a91610a07ed894ed1951c1` | `d7ef31d1c10f4b5b1c65886e331f93d702dada9df334606e65f770b2d5bc127f` | Verify the carried arm against its v6 summary before accepting v7 rows in the same study. |
| `demo/stage5/freeze.py` | `1713ebfb77b686135db05a5cfdac0fba77f4ab6b67d6afeeef13d08658927064` | `893709425aca35af605165e6376c18c9e936d95c7ebe5e54a0f5d17b9dd6a6fb` | Bind v7 to v6, the final A records, r11 and the new scripted batch. |
| `demo/stage5/main_run.py` | `27514476a9345813674f97e7fa5077de1347921a332ca830080a777f995378e7` | `acc246a6342ff00fec6217bccea18a22e8447f36d53f73ff64f7de39799ee636` | Match list and tuple slots, preserve A provenance and limits, and widen only the hang budget from A2. |
| `demo/stage5/test_freeze_v3.py` | `897ba9a86c8d70270d6d2dd7e03e9192ba7c9098ea551e8d453a61a3f5efa5b2` | `92bb8009463a45f0d23e74a006db19ecd8ae135eb45f21d003c1e9020759e0f9` | Check the saved v6 manifest, all 12 designs and v7 continuity while keeping the historical checks. |
| `demo/stage5/test_r10.py` | `e69c2fab4d853fa13005f3a8e7c9af75530ed3ae5a6b8777f85f5df149d075fd` | `889a382b03536a33ca776b568fbd3e1b2da2336ac867cdb34602937c1461d19b` | Exercise the new slot and arm hang limits on A2. Keep the single non-hang retry. |

## Parent and batch pins

The parent moves from v5 to v6. The fresh dry batch replaces the acceptance check for v7. The v6 input files stay pinned at their original paths.

| Input | v6 SHA-256 | v7 SHA-256 | Reason |
|---|---|---|---|
| Parent manifest | `928fad4ba771c0889bfd24280f8c627d6c957c99ece2fc0c5eb1d23bc0d44def` | `c180ac1a1bcff586b427507ee6a8c83522e96af314a1b5b194aa6d8da6f3c113` | Continue after completion of arm A. |
| Dry `acceptance.json` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` | Verify `dry-20261218T060057110034Z` under r11. |
| Dry `summary.json` | `94299a7326a5c0750ee82d856b285fc19d736a2385b1be42d4bd1a0217ff3b28` | `a2451252749aa50527c5c47fd0eae6c657ce20c98b592dce7a2c183e6ebee666` | Verify `dry-20261218T060057110034Z` under r11. |
| Dry `journal.jsonl` | `706c3f1ce3230c5fdfe7ef651fd5646da995718abb12ecbcc188cd81b252e68a` | `9f0d306ef041f1cf15a05a6272b3f190577bfa95cef8ebc7a5a7461f4778ada7` | Verify `dry-20261218T060057110034Z` under r11. |

## New inputs

| File | SHA-256 | Reason |
|---|---|---|
| `demo/stage5/DESIGN_stage5_eval_20261218_r11_addendum.md` | `0e725ca78853751f724eeb03db0bfa5c8abdfcedc3fd35c76d9cd2428222a3da` | Pin the owner decision. |
| `demo/stage5/FREEZE_MANIFEST_20261218_v6.json` | `c180ac1a1bcff586b427507ee6a8c83522e96af314a1b5b194aa6d8da6f3c113` | Pin the parent manifest. |
| `demo/stage5/runs/main-20261217T155446501604Z/A/status-000482.json` | `cf320632c921acb9c155c83499881957b05e30c9799c4cc9e3988610e9dbcf5d` | Bind the complete 482-entry arm A chain. |
| `demo/stage5/runs/main-20261217T155446501604Z/A/summary.json` | `c827e1416a08b5902ee4bcebbfd8685174402e7ccdd0faf361cb950094e28c9d` | Bind the carried 240 slots and the excluded attempt. |
| `demo/stage5/test_r11.py` | `352035416fa0ca71a0a505b260b46019d36ea01aea29edffa7ef5b163939218c` | Cover mixed slot representations, boundary cases and unchanged retry limits. |

The manifest also pins this decision record and the v7 checklist. No v6 file pin was dropped. All five schedules match v6.

Before A2, arm A has one INFRA_HANG and one corresponding retry in ENFORCED, zero in PLAIN and zero TRANSPORT retries in either condition. No other arm has started.

The agent can read its own token and could send it to an allowed vendor host.
