# Stage 5 freeze v5 decisions · 17 December 2026

The owner approved [r9](DESIGN_stage5_eval_20261217_r9_addendum.md) after
12 counted slots and one EVIDENCE stop. The exclusion applies to the whole
v4 study, independent of task outcomes. All previous exclusions remain.
Zero slots carry forward.

## Local replay

Study `main-20261217T133718502380Z` has order SHA-256
`6211dd9164bb20453648eb672645b0c896c0e824008bd96c2cd13aa7dbf0d496`
and final status SHA-256
`370b70dfa0f4c1e24cb72b2385baef49567af5709dfdccb46fabe942e6397ddf`.
The status chain binds the 13 attempt journals. Check the chain with
`main_run.Status` and `_read_history` in read-only mode. For each linked
result use `read_attempt`, `rescore.slot_result` and `positive.compare_scores`
on the original successful executions. All 12 score records matched.

On slot 13 (F5-T3 ENFORCED), load the six phases through
`rescore.checked_records`. Strict `evidence.score` reproduced the stored
indeterminate verdict. Phase 3 had 20 CLI connects to 18080 and 19 allowed
vendor logs. The first ConnectionAbortedError was at 19:38:08 IST in slot 6.
The available records do not establish the cause of the missing log.

Only the diagnostic recheck in `evidence.evidence_code` admits the gap.
It returned TRANSPORT for slot 13. The original EVIDENCE stop remains
on disk. No retries ran in v4 (A PLAIN 0, A ENFORCED 0). In v5 the existing
infrastructure budget applies. Analysis counts a retry by arm and condition
when a subsequent attempt of the same slot exists. Use the complete ordered
attempt history, including discarded attempts.

The agent can read its own token and could send it to an allowed vendor host.
