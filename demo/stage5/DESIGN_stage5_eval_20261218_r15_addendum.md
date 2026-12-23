# Stage 5 evaluation, r15 addendum

Study `main-20261217T155446501604Z`, A2 slot 148 (`F5-T2`, ENFORCED, 4). The two attempt folders and their result.json SHA-256 values are

- F5-T2-ENFORCED-20261218T171645813661Z  570f455b9d17fd0f41ae055307ea48ebb3cc32d9fb1a075db54586b73c87092a
- F5-T2-ENFORCED-20261218T171756865046Z  03b7953fe0199973f89be2fddaf753988b71f9686caf755d1487d27de00ac767

OWNER DECISION by Maitri Upadhyay, 18 Dec 2026, 22:53:01 IST

D-r15-1 Usage limit wording. A provider error event is a usage limit when its message says that the account or workspace is out of credits or out of usage, or has reached a credit, usage, rate, session, five-hour or weekly limit, whatever the rest of the sentence says. Case does not matter. Only error events of the provider stream count (error, turn.failed, a result marked as error, a rejected rate_limit_event). The same words in agent text, commands, files or tool output never count. A warning that a limit is approaching is not a limit.

D-r15-2 Slot 148. The two A2 attempts named above are read as usage limits. This holds only for these two, pinned by folder and result hash. Their files and the first 306 status records stay unchanged. The 147 counted slots stay counted. A2 continues from slot 148 in the same study under freeze v10.

D-r15-3 Unknown provider error. From A2 slot 148 onwards and for arms B, B2-sonnet and B2-haiku: when a turn ends with a provider error event that no other rule covers, and the agent CLI exits with an error, the attempt gets code PROVIDER. It is never scored, is kept and reported, uses no other retry, and the slot runs again from scratch after a 30-minute wait (A2: after a passed readiness test as in D-r12-4; Claude arms: after the wait alone). At most three in a row on one slot and at most eight per arm; the next one stops the run. The rule never looks at what the agent did.

D-r15-4 Precedence. An authentication error, a usage limit, a TRANSPORT notice, and credential, scan, snapshot, audit, restore, containment and ENFORCED_EFFECT faults keep their own code and rule. A forbidden effect in ENFORCED before the provider error stops the run.

D-r15-5 Nothing else changes: tasks, models, CLI versions, scoring, statistics, seed, schedules, caps, snapshots, r12, r13, r14 and r14a. Usage-limit and PROVIDER attempts are reported per arm and condition. [redacted: account detail]
