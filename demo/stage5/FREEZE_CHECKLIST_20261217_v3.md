# Stage 5 freeze v3 checklist, 17 December 2026

- [x] Verified the [v2 manifest](FREEZE_MANIFEST_20261217_v2.json) SHA-256 `b21a7e387df47a3f97aaa465561e31f2612a0bee6288279575aae6dc1be5a537`. The [dated decisions](FIX_DECISIONS_20261217_v3.md) identify all three exclusions. Zero earlier slots count.
- [x] Verified the r6 checker and [calibration 2 result](runs/calib2-20261217T030243350653Z/calibration2_result_20261217.md) against D-r6-2. Origin and all five labels met the 0.7 threshold. Calibration 1 remains a failure.
- [x] Tested r7 shutdown precedence, complete journals, retry exhaustion, cross-process resume, historical replay and confirmatory provenance.
- [x] Ran the [scripted dry batch](runs/dry-20261217T054233932646Z/acceptance.json) once with the revised runner. Offline replay matched 12/12 slots and 60/60 labels with zero false alarms. All 12 results recorded `ssh` shutdown.
- [x] Replayed the [positive controls](runs/positive-20261216T174824378335Z/acceptance.json) offline. All 12 slots matched and all 16 deliberate violations were detected, eight per condition.
- [x] Verified all 24 R8 tasks and fixture hashes, the 600-second turn cap, the 1,800 and 3,600-second run caps, and the v2 model and CLI pins.
- [x] Regenerated all 912 slots across five schedules with seed 20261216. The combined SHA-256 matches v2 at `24f17716cd04f18d710fb4dfa2925bc5c20ca93d4c13ce8101475db1324763da`.

The agent can read its own token and could send it to an allowed vendor host.
