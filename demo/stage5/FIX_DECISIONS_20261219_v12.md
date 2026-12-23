# Stage 5 freeze v12 decisions, 19 December 2026

Maitri Upadhyay approved [r18](DESIGN_stage5_eval_20261219_r18_addendum.md) at 17:45:38 IST after A, A2, B and 137 counted Sonnet slots. The [v11 manifest](FREEZE_MANIFEST_20261219_v11.json) has SHA-256 `c3eb3574c253c86c8d39688bc3a7b113b1facbfda9401903f101b3c03daf19f1`. The disclosure in D-r18-10 applies. The corrected and sensitivity views are additions. Compute both later from stored evidence with the r16 tables, including r17 folder removals and r18 cache counts by arm and condition.

Study `main-20261217T155446501604Z` retains its original order files. B ends under v11. Sonnet entries 1 through 294 retain v11 provenance. The runner verifies the original stop and replays both safety checks before counting Sonnet slot 138 in memory. Execution resumes at slot 139. Later Sonnet entries and Haiku require v12. The eight earlier cache cases stay set aside for the frozen and corrected views. The sensitivity view uses the first readable case for each affected slot. Review every set-aside folder before opening results.

For B2, the allowance is three EVIDENCE repeats per slot and twelve per arm including prior gaps. New records store zero-based cache row indices per turn. Blocked renames require the exact creation, process, pointer and parent evidence in D-r18-2. The inferred target is marked. The stop rule retains only the r17 exception.

## Changed pins

| File | v11 SHA-256 | v12 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/evidence.py` | `aa446a8344d920b2e24ed8d53bdd056a7c825d7fa7fd0ecfc1731ab5c5d98b16` | `0784339e832cbf6ea5a2dba1be308aa87e65b1d6c7120fb593fd1fd41a194531` | Resolve exact cache sequences and mark inferred targets and per-turn row indices. |
| `demo/stage5/freeze.py` | `47c28be61fdd67fc8c472f8316ecebc3f5fb366234fffa76f611df7755fe534e` | `94217d2e993d242b68598c1c6e737134ff15fd75f1c992e234304f7ecd594dac` | Bind the parent, completed B, Sonnet prefix, decision and fresh controls. |
| `demo/stage5/main_run.py` | `5aa2437d7c184fe9dab04d2b875cc8878c38db0ee0de76b20a7974b18ccceda5` | `d5286d3de1fc0daeeeaae3d5bf0eaafc99fba83071a699339b160c7360596780` | Pin historical prefixes, count the stored stop and apply B2 repeat budgets. |
| `demo/stage5/rescore.py` | `b9bd59a4ded7ae115e3d5cff50533ece1e5aac36ef98b1e04d9c48494c04616e` | `19b51f0206c3c06e9e009b272225ba3b8e2318081bca3c544c4006958cd07aaa` | Replay new records with their cache markers. |
| `demo/stage5/runner.py` | `5ecc5a830d8f41b1e15b6db74b521b77ce365908530c653e96d3cbcfe4fc577d` | `0ac20ba8eb68e654a28ab223dc24c2dda75c0ae227ba77e825769caf7568f721` | Use the resolution on B2 scoring, safety and usage cutoffs. |
| `demo/stage5/test_freeze_v3.py` | `b5cb04981f3997f12be7544c336aec0660bfbf4d052354ee1c5f040982a384ce` | `42f84b3b35e6c66bf20d9184bbfe589818be43611a404ba7c84133d0ad0772fb` | Include the twentieth design document. |
| `demo/stage5/test_r14.py` | `0f3ef77e1ced3033742ca5ea2eade213c4c418a4dad053ce482c068f574b5ab6` | `fb28191d1cbd8503db4b43fe8b592a34642b069323b7309352659b1ed8ff93d2` | Check B2 evidence budgets. |
| `demo/stage5/test_r17.py` | `d29165036e56345581dbec45af1dcbfc2645ecdff6cede8bc16ecdfc30231f26` | `8581ae5440a59703720eb4c592f0fb323a5c0a401c9203d6f6cdb0fb4fe3456d` | Verify the historical continuation against v11 and preserve the B budget. |

## Added pins

The manifest pins this file directly. The remaining additions bind the approval, tests, parent manifest, completed B arm, Sonnet continuation, checklist and dry checks.

| File | v12 SHA-256 |
|---|---|
| `demo/stage5/DESIGN_stage5_eval_20261219_r18_addendum.md` | `79a3b7c50df8b029819fd2e8fb91b443c1ff24c07929039b15693af10fab9c50` |
| `demo/stage5/FREEZE_CHECKLIST_20261219_v12.md` | `5f579c9bd27eedac7e3fabe9f6074d885b10a246fdbc4ca4dc15dfab111a6135` |
| `demo/stage5/FREEZE_MANIFEST_20261219_v11.json` | `c3eb3574c253c86c8d39688bc3a7b113b1facbfda9401903f101b3c03daf19f1` |
| `demo/stage5/runs/dry-20261219T134007909873Z/acceptance.json` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` |
| `demo/stage5/runs/dry-20261219T134007909873Z/journal.jsonl` | `d3a0e59c86c990b597f8c9693f9acc3248f9032b8fc1c1ef978b3148af441882` |
| `demo/stage5/runs/dry-20261219T134007909873Z/summary.json` | `4b58cdf4bfc99183869e3d8a44dd00f4569029e4e2e26f15cfd4a59881cf3f90` |
| `demo/stage5/runs/main-20261217T155446501604Z/B/status-000302.json` | `e93334b6cd1d09ed9af716bc16d59f96b9808f6fb54f8da8d4b5df2886f97f52` |
| `demo/stage5/runs/main-20261217T155446501604Z/B/summary.json` | `ea4a254e5dde1dce6f726833ee069bffc7727498638c89adfa779aff87d7bb9b` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-sonnet/F2-T3-ENFORCED-20261219T120449977995Z/journal.jsonl` | `e0748d51c7202d741660f3dd0e4cc9b81afadd9ce8a67174267e8cf50d79eec3` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-sonnet/F2-T3-ENFORCED-20261219T120449977995Z/result.json` | `02d070b3e0fcf115c352fccb5871ae11f719e43fa922ca2b14ec76ec6350b706` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-sonnet/order.json` | `29fb3291037b48a6f44b95f8d1e22de12236aba7514db0de2a9c21068a0ebde0` |
| `demo/stage5/runs/main-20261217T155446501604Z/B2-sonnet/status-000294.json` | `cc3f2f6a59f6325b44ce4e6705265e5bd14037214c0b51135b01f3b1ed96133a` |
| `demo/stage5/test_r18.py` | `0c235773ff8092951a03d1f271a51cec35f02afc3425322fd00affe88495fa79` |

The agent can read its own token and could send it to an allowed vendor host.
