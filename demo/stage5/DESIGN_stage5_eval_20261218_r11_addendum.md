# Stage 5 evaluation · r11 addendum

OWNER DECISION by Maitri Upadhyay, 18 Dec 2026 11:14 IST

D-r11-1 Reporting. In main_run.py, transport_retries() compares row["slot"] == event["slot"]. A slot read from disk is a list and a live slot is a tuple. That mismatch made the live counter print 0 for the slot 132 INFRA_HANG retry while replay counted 1. Compare both slots as tuples. This changes reporting only. No score or record changes.

D-r11-2 Hang limits from A2 onwards. Allow at most two retries per slot for INFRA_HANG. A third hang on the same slot stops the run. Allow at most eight hangs per arm. The ninth stops the run. All other r10 and r10a rules stand. Hangs are never scored. A forbidden effect in a completed phase stops the run without retry or scoring. TRANSPORT under r9 and all other retry rules stay unchanged.

D-r11-3 Continuity. Arm A of main-20261217T155446501604Z stays as recorded under freeze v6. Carry all 240 counted slots forward without re-judging its counts.
