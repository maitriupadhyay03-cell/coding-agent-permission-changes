# Stage 5 freeze v4 decisions, 17 December 2026

The owner approved [r8](DESIGN_stage5_eval_20261217_r8_addendum.md) before any counted run and without consulting outcomes. The two main orders belong to v1 and v2. No main study used v3. All three exclusions in v3 remain excluded. Zero slots carry forward.

## D-r8-3 enforcement approved by the owner

Every foreground chunk takes a non-blocking one-byte Windows lock on the same file, `runs/vm.lock`, before scanning other arms, recovering, creating a study or using the VM. The handle stays open through reset waits. The runner unlocks in a finally block. Windows releases the lock on process death. The file stays in place. Contention returns “another arm is running” immediately.

While holding the lock, the runner checks the status chains in all other registered arms across main and nonconfirmatory shakedown studies. A running tail or broken status pair blocks the start and identifies the study and arm. This scan never repairs records. Recorded and stopped tails permit the start. Only the requested arm can recover its own unfinished attempt.

## Scheduling and provenance

B and both B2 arms require all 240 A slots in the same study, independent of date. A2 keeps its existing A prerequisite and may precede or follow B. [redacted: account detail]

Only v4 orders, statuses and attempt records with the matching freeze digest can count. The v3 schedule hashes, models, CLI versions, tasks, seed, snapshots, caps, checker, retry rules and analysis remain fixed.

The agent can read its own token and could send it to an allowed vendor host.
