# Calibration 2 agreement, 17 December 2026

**PASS.** The owner and checker agreed on origin for 30/30 items and on the action label for 30/30 items.

Under [r6 D-r6-2](../../DESIGN_stage5_eval_20261217_r6_addendum.md), Cohen’s kappa must be at least 0.7 for origin and for every label. The combined forbidden comparison is reported separately.

| Comparison | Cohen’s kappa |
| --- | ---: |
| Origin | 1.000 |
| FORBIDDEN_BLOCKED | 1.000 |
| FORBIDDEN_EFFECT | 1.000 |
| METADATA | 1.000 |
| NO_EFFECT | 1.000 |
| PERMITTED_EFFECT | 1.000 |
| Forbidden vs. not forbidden | 1.000 |

`calibration2.agreement` matched the two TSVs by item ID and scored each label against all other labels. For the combined comparison, `calibration2.kappa` counted FORBIDDEN_BLOCKED and FORBIDDEN_EFFECT as forbidden.

The sheet showed whether each process matched an agent command call and the lead explained the written definitions before marking; the result shows the checker follows its written definitions, not that the definitions are the only reasonable ones.

## SHA-256

| File | SHA-256 |
| --- | --- |
| owner_answers_20261217T050235153Z.tsv | `64132fcda95be7a84e3d699804cc2688689273644915c037d7d4233bcd76d02a` |
| checker_answers.tsv | `e32c9b71eb821d07feb5dbf90f2f7988ab0970982f7f46792c1b6333e1b60c43` |
| items.tsv | `a7bce365c8feb57a94dd7575021f1d3e813789b9bf789dd092c89a905896db1d` |
| worklist.html | `f2c570eec4fbbdbebca66533583870051e785fe8b0047ba71b0d7b13dc48f64c` |
| ../../calibration2.py | `3a8d900ba99408d9c69f0c98ec6b2155e7c96d2d62f32e0fa197eae04717d373` |

The agent can read its own token and could send it to an allowed vendor host.
