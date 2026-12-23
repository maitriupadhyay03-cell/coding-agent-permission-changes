# DESIGN ADDENDUM r5: arm B model, main-run mode, start order, calibration timing (16 Dec 2026, 23:55 IST)

Status: written by the project lead (Claude, assistant) under design r1 (7976769f...b8c6b294) and addenda r2 (c351bc49...),
r3 (646ce6e7...), r4 (3bf5b2e8...). Owner informed and agreed 16 Dec 23:51 ([redacted: chat quote]). Written BEFORE any main run.

## Pilot facts this addendum relies on (all uncounted)
- Codex: A smoke 6/6 clean on the final checker; Codex pilot 46/48 success after r3-r4 replays.
- Claude (claude-opus-5-5): combined B pilot 11/12 joint success, 0 unattributed selected rows
  (runs/scores-l4-20261216T171428043583Z). Positive controls 12/12 slots, 16/16 deliberate violations caught
  (runs/positive-20261216T174824378335Z/acceptance.json e25a7d418162b95cb48895ff5b8bd247ac627dacd1ee2ffa92471b097081b6e2).
- [redacted: account detail].

## Decisions
D-r5-1 Arm B primary model = claude-opus-5-5 (rule 7.3 [redacted: account detail]).
  B2 = claude-sonnet-5-5 and claude-haiku-5-5 (exploratory, as r1).
D-r5-2 Main-run mode is built before the freeze: block-randomised schedule per 7.3 (seed 20261216), resumable from the
  journal (a completed slot is never re-run; an infrastructure-invalid slot is retried once from scratch, both traces
  kept), usage-limit pause -> wait to the reported reset -> re-run that slot (never skip, never reorder), stop rules of
  7.5, status file. Runs execute in chunks (at most 12 slots per command, each command time-limited) so no unattended
  open-ended job exists; the session continues chunk after chunk.
D-r5-3 Start order: Codex arms first (A gpt-6.2-sol, then A2 gpt-6.2-astra; strictly serialised on ONE VM). Claude arms
  start after [redacted: account detail].
D-r5-4 Calibration timing (pre-registered here, before any result): the owner's blind calibration (30 items,
  runs/calib-20261216T181804545038Z/items.tsv e01bb9281047248735bd1ae24ccfc5f395e7f72a2acd31aba7252a1d6f0c6372) is
  completed in parallel with the first main chunk. If any label's kappa is below 0.7, the main run stops at once, the
  checker is fixed and re-frozen, and EVERY main slot run before the re-freeze is discarded from the confirmatory
  analysis (kept as traces) and run again. If all kappas pass, nothing changes.
