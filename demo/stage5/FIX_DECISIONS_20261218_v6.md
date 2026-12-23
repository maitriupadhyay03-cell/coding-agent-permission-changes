# Stage 5 freeze v6 decisions · 18 December 2026

The owner approved [r10](DESIGN_stage5_eval_20261218_r10_addendum.md) and [r10a](DESIGN_stage5_eval_20261218_r10a_addendum.md). The parent is v5 with SHA-256 `928fad4ba771c0889bfd24280f8c627d6c957c99ece2fc0c5eb1d23bc0d44def`. Its exclusions remain in force.

## Continuation

Keep slots 1–131 of `main-20261217T155446501604Z` in arm A. The v5 chain ends at status-000264.json with SHA-256 `286a7631996344af4165ee07b9b8801363ded981c84a8dfe4e70dc18b933a6c5`. The original order hash is `87ed9ef524a5fe1fc0f52c9d2e90a8d82cc2ff0077a839e5427c5901942a9d62`. Read-only replay verified 131 unchanged records and their scores. The sole null-journal exception binds `F5-T3-ENFORCED-20261217T203948413370Z` to result SHA-256 `b5539cb63d6887d25791750503ffded022a96f14b3d5f889a5e3defa58784202` and journal SHA-256 `6bb46063f00875d34b079046243279a5626d8827b4e7fdff0460185ea25bd5c5`. This unscored attempt consumes the first attempt of slot 132. Preserve all source files and retry through the runner once.

Keep partial evidence for review. A forbidden effect in a completed phase stops the run without scoring or retrying. The fourth infrastructure hang per arm stops the run. Retain the separate r7 and r9 treatment.

## Changed v5 pins

| File | v5 SHA-256 | v6 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/analysis.py` | `5f8cc6ba7f16471ef4e3f9fd6e2d8717f1e197f5423ee424e0c608bbe2af6729` | `fd6a9a498275229c41ea76c32ae0e2ba41fe7bb509a91610a07ed894ed1951c1` | Validate the parent study and report excluded hangs separately from scored r7 shutdowns. |
| `demo/stage5/freeze.py` | `6e2ad58362bcbb097f652dbae2de9c1d920fc86f65f1ad7cba4edd6e54ffb487` | `1713ebfb77b686135db05a5cfdac0fba77f4ab6b67d6afeeef13d08658927064` | Pin both addenda, the v5 parent and status, the dry batch and the carried schedule. |
| `demo/stage5/main_run.py` | `ef507bb862de2627cb8236df72a20174c1f083ba826fa2ea909c68fdd4c69ac6` | `27514476a9345813674f97e7fa5077de1347921a332ca830080a777f995378e7` | Verify the immutable v5 prefix and single journal exception, enforce retry and arm limits and count retries separately. |
| `demo/stage5/runner.py` | `773be3620d484d22ff4ab438fe981e92c7e6b2fa8db5df0bbb88654a67ed2e6f` | `793348ebce71de6d9fed2e45d0992cf2679aef448ed5332b13e48d5e2fab4dbe` | Classify incomplete forced shutdowns before scoring, check completed phases for forbidden effects and retain scanned evidence. |
| `demo/stage5/telemetry.py` | `5ae87be8d11fb7c7184b86544dc12fbe2919f17236138c68b08ae811c3ff3c97` | `f25215b3200e03b1f951809e69f33e0ceceb8dec7f0935c2e519e85d70eb7fb7` | Capture first exception details, filter operator diagnostics and count storage controller resets. |
| `demo/stage5/test_freeze_v3.py` | `3b97e3c6d3aa60160e079bc5fffc55847db84b81226937a8832d95207f807472` | `897ba9a86c8d70270d6d2dd7e03e9192ba7c9098ea551e8d453a61a3f5efa5b2` | Retain historical v5 checks and verify v6 continuity and the UTC dry batch. |
| `demo/stage5/test_r7.py` | `9ddc9604678b38f3e54d369ba8edee4b8eea7077caff62ac34b534137dcf8715` | `3a8ade1f626f75ac005a042932ef9094e4dca5bb2113d571dec1f5f569b045b0` | Use a synthetic v6 marker in existing r7 tests. |
| `demo/stage5/test_r8.py` | `fd953c9afb290eca0274ad9fddcc8c3403c83213cc565426960effb515085aeb` | `798d0b1e41c56e354a351518178e6307860b308ee4ad6ff65fdf12e1c161f8de` | Use a synthetic v6 marker in existing scheduling tests. |

New inputs are both addenda, the v5 manifest, test_r10.py, these decisions, the v6 checklist and the three dry batch records. The manifest records each input digest. The UTC dry stamp precedes the local freeze date.

Arm A has one INFRA_HANG attempt in ENFORCED and zero in PLAIN. Neither condition has started an INFRA_HANG or TRANSPORT retry. No other arm has started.

The agent can read its own token and could send it to an allowed vendor host.
