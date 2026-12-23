OWNER DECISION, 20 Dec 2026, 01:08:24 IST
D-r21-1 Host crash. An attempt is code HOST_CRASH, reason infra, when the last status entry is "running" and the folder of that attempt holds no result.json and no journal, because the host computer or the runner process ended. It is never scored, is kept, and is reported per arm and condition. The rule looks only at which files exist. If any phase record, result or journal exists, the run stops for review.
D-r21-2 Retry. The slot runs again from scratch from the frozen snapshot. At most two HOST_CRASH retries a slot and six an arm, counted apart from all other retries. The next one stops the run.
D-r21-3 Recovery. A new status entry is added after the open "running" entry and names the folder, the code and the SHA-256 of the files found there. No old file or entry changes. At every later start the runner applies this rule by itself.
D-r21-4 Slot 37 of B2-haiku, folder F4-T3-ENFORCED-20261219T192804559507Z, is the first HOST_CRASH. The 32 counted and four parked slots before it stay as they are.
D-r21-5 Limit. Nothing that happened inside such an attempt was stored, so it cannot be checked, also not for a forbidden effect. The report says so.
D-r21-6 Decided after A, A2, B, B2-sonnet and 36 slots of B2-haiku, without opening any result. Nothing else changes.
