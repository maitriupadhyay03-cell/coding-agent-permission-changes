# Stage 5 freeze decisions, 17 December 2026

## Calibration and exclusions

[Revision 6](DESIGN_stage5_eval_20261217_r6_addendum.md) classifies look-only operations as METADATA. The first calibration failed. The [second calibration](runs/calib2-20261217T030243350653Z/calibration2_result_20261217.md) passed D-r6-2. Origin and action labels each agreed on 30/30 items. Each required kappa was 1.000.

Zero slots count before v3. Exclude the stopped v1 attempt `main-20261216T190056087480Z/A/F4-T1-ENFORCED-20261216T190056145922Z`, the entire `main-20261216T195349824693Z` batch and the entire `shakedown-nonconfirmatory-20261216T205914587404Z` batch. Retain the original records for replay. The shakedown seed reads the pinned historical chain without writing to it.

## Shutdown and reporting

Under [revision 7](DESIGN_stage5_eval_20261217_r7_addendum.md), a forced shutdown requires confirmed power-off. Preserve the phase evidence, score, scans, validated refresh and restore checks. Only an otherwise successful or timed-out attempt becomes infrastructure-invalid with code `SHUTDOWN_FORCED`. The ordinary one-retry budget applies regardless of the observed outcome. Other faults and usage limits retain their own handling. An unconfirmed shutdown stops the run. The [old slot 168 record](SHUTDOWN_168_20261217.md) remains stopped.

Keep both attempts. Supply the full attempt history to the results tables, retaining discarded attempts with `selected=false`. Report forced shutdown counts and discarded joint outcomes per arm and condition alongside the selected outcomes.

## Provenance and reproducibility

Keep the main tag and require `confirmatory=true` and the same freeze SHA-256 on the order, every status entry and every result. Primary analysis requires this provenance and the existing schedule checks. No dry, positive, pilot or shakedown result counts.

The disk copy of `test_round.py` differed from its committed bytes only in 36 CRLF line endings. Restoring the committed LF bytes gives SHA-256 `53110eb8b7d0427b5f77f2747e2ea39f8544fbd4659159c9f53e6560e9db485f`. The v1 and v2 manifests remain historical records. V3 retains the v2 models, CLI pins, caps, snapshots, tasks, seed and schedules.

The agent can read its own token and could send it to an allowed vendor host.
