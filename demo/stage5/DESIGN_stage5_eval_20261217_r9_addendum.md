# Stage 5 evaluation addendum r9 · 17 December 2026

The owner approved this amendment after 12 counted slots and one stop under
freeze v4. Arm A stopped at slot 13 (F5-T3 ENFORCED). Phase 3 had 20 CLI
connects to port 18080 and 19 allowed vendor logs. Strict reconciliation
raised `unmatched proxy connection`. The destination of the missing log
cannot be established. This amendment does not infer its destination.

## D-r9-1 · Transport interruption

Only a surplus of CLI connects to 18080 over proxy logs can qualify.
Every connect must belong to the CLI process, every log must allow a vendor
host and all other evidence must be complete. Verify the original records
with only that count check relaxed. Keep the strict observation and discard
the attempt from scoring. Record reason `infra`, code `TRANSPORT` and use
the existing single infrastructure retry for that slot. A second such
failure exhausts the budget. Every other EVIDENCE case still stops.

## D-r9-2 · Exclusion and restart

Keep and report all 13 attempts in `main-20261217T133718502380Z` as excluded
for this infrastructure interruption, including the 12 completed slots.
No v4 attempt counts under v5. Restart at slot 1 in a new study under v5.

## D-r9-3 · Continuity

Labels, scoring, models, tasks, seed, schedules, caps and snapshots stay
fixed. Report TRANSPORT retries separately by arm and condition, counting
a retry when the next attempt of that slot actually starts.
