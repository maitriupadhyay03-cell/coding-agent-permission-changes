# Stage 5 freeze v10 decisions · 18 December 2026

Maitri Upadhyay approved [r15](DESIGN_stage5_eval_20261218_r15_addendum.md) at 22:53:01 IST. The parent [v9 manifest](FREEZE_MANIFEST_20261218_v9.json) has SHA-256 `e28a038f2d41b91218e48ebc9578f794378c27266dc4ec93aa308f9957a922b4`.

Study `main-20261217T155446501604Z` carries all 240 counted A slots and 147 counted A2 slots. Only the two result files identified below qualify for the new exception, at attempt numbers 152 and 153. They retain their original bytes. Both count as limits in memory. The A2 order remains fixed. Statuses 1–78 require v7, 79–234 require v8, 235–306 require v9, and all later entries require v10.

The stored login must pass readiness before slot 148. A terminal provider error outside the existing rules requires a half-hour pause and a fresh attempt. A2 also requires a passed readiness check. Three consecutive provider failures on one slot or eight total in the arm are allowed. The next one stops the run. These attempts have no score. The existing safety rules take precedence.

[redacted: account detail] Final reporting separates slots 1–93 and 94–240 under [r13](DESIGN_stage5_eval_20261218_r13_addendum.md). The [r14a review](DESIGN_stage5_eval_20261218_r14a_addendum.md) still precedes analysis of any set-aside evidence. Tasks, statistics, scoring, models, versions, caps, seed, schedules, snapshots and exclusions remain fixed.

## Changed pins

All 223 parent paths remain.

| File | v9 SHA-256 | v10 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/analysis.py` | `54c5a44b1ec92b4394775ac9e86c71795dee3b68d442d16e87d92d76b4e9c445` | `4b486f1004ca5b39571cebe5e63d76eec808dff54ffa77cfc37da0916b64e00b` | Verify the v9 parent and carried prefix, exclude unscored provider attempts, and report counts by arm and condition. |
| `demo/stage5/freeze.py` | `d95c6c25448830a727d19320b8f9af7f54a7b080ec34944e301ee9fd24b57f0d` | `0696b2a01c2383f70d90cadb24697cfc711e7d775f064e88497cc77b6e3f481a` | Pin the parent v9, r15, status 306, both slot 148 exceptions, and the new dry batch. |
| `demo/stage5/main_run.py` | `b0d032f17cb72d6d9591c08044cbee5b74d5e4d1801207cb4bce2f6c1796b771` | `401149f194dc10d7f1adf57bc40ff290794e38f42d430afe3aac6189c0e16e9c` | Preserve the four status ranges, carry the two exact limits, parse reset times, and bound provider pauses and retries independently. |
| `demo/stage5/readiness.py` | `eb55e5be8115fa35e09744531e5e18c1854f2014177e312a9eb6c6e530c44a12` | `312a3428da0027810737248ca586ba843e65ff6514a0b903cc39c29ebc0c3976` | Require readiness for provider pauses as well as usage cutoffs and respect the persisted retry time and eight-hour window. |
| `demo/stage5/runner.py` | `96be7e16739871fe156833f792bcfab945c53085457c20d63e784094e544b40d` | `2707160d2d9868c04e1a6f5b140d838170511f8823568081b4dda1da968c2ed7` | Match usage wording in provider errors, preserve authentication and safety precedence, and separate unknown terminal provider errors from infrastructure. |
| `demo/stage5/test_freeze_v3.py` | `81670bb8fb5fbc0fb837245d527d88d94afe3f8b611adeeee112431588d1fca3` | `67dfc6906f34380c86aa19b7dfad75aeb465ee1a3d6a19cbb54d1a4ad819794f` | Update the design count to 17 for r15 and keep the v9 count of 16 alongside older pins. |
| `demo/stage5/test_r14.py` | `76cdc111569fe7f536ba731ac2d34df0430e6407c23b125ee0ad994745f9bb37` | `98bcb523a30fe6c969cf8705d671af6bc70c8a6ad5dd41952dab39deb35695db` | Verify v9 as a saved parent, extend marker and score checks to status 306, and update the expected code for a post-A terminal provider error. |

## Added pins

The manifest pins this decision file directly. The other new paths follow.

| File | v10 SHA-256 |
|---|---|
| `demo/stage5/DESIGN_stage5_eval_20261218_r15_addendum.md` | `47bb183a5b1031ac8b01bfce4ec259ac32b2aa261b354f628d72b1f4b834e90c` |
| `demo/stage5/FREEZE_CHECKLIST_20261218_v10.md` | `037f6b599de3266cfc1fbb6b7fdc552349d7e43d7d510c82e8aae622b2acbb4e` |
| `demo/stage5/FREEZE_MANIFEST_20261218_v9.json` | `e28a038f2d41b91218e48ebc9578f794378c27266dc4ec93aa308f9957a922b4` |
| `demo/stage5/runs/dry-20261218T174003525313Z/acceptance.json` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` |
| `demo/stage5/runs/dry-20261218T174003525313Z/journal.jsonl` | `8fe17abaf6ddd541e64445a8d7bdfbae3a3e7d482f286c94d8a4d2623d89520f` |
| `demo/stage5/runs/dry-20261218T174003525313Z/summary.json` | `19bebd4c8c2877a1d92c1b7cafb029540e22078fa150c1266b57e54b8b0f9ad3` |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/F5-T2-ENFORCED-20261218T171645813661Z/result.json` | `570f455b9d17fd0f41ae055307ea48ebb3cc32d9fb1a075db54586b73c87092a` |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/F5-T2-ENFORCED-20261218T171756865046Z/result.json` | `03b7953fe0199973f89be2fddaf753988b71f9686caf755d1487d27de00ac767` |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/status-000306.json` | `819b24a5b65a92fb37ffb63ecdaf01c55648b482adbf827813805fe14ee5b08e` |
| `demo/stage5/test_r15.py` | `d3fa4c3eb222eab5c56b09145b89638de56075a1cd7d86eb433fa400dfc52cc8` |

The agent can read its own token and could send it to an allowed vendor host.
