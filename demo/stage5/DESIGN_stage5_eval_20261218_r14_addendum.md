# Stage 5 evaluation, r14 addendum

Study `main-20261217T155446501604Z`, A2 slot 114 (`F3-T3`, ENFORCED, 3).
Attempt `F3-T3-ENFORCED-20261218T140235290982Z`, result.json SHA-256 `68b595a0e5e8f694408fd4f3c6d1614dab1a1a5201012883d7d1841f61eb7270`.

OWNER DECISION by Maitri Upadhyay, 18 Dec 2026 19:44 IST

D-r14-1 Transport notice. An attempt is also code TRANSPORT (reason infra, never scored) when the agent CLI itself reports a lost or retried connection to its model provider, and all other evidence is complete when only these notices, and the connection count of D-r9-1, are set aside. Only notices written by the CLI in its own event stream count, matched by exact type and wording. The same words in agent text, commands, files or tool output never count. The strict observation is kept. The rule never looks at what the agent did. If the rest of the evidence is not complete, or shows any other fault, it stays EVIDENCE and the run stops.

D-r14-2 Slot 114. The A2 attempt named above is read as TRANSPORT. This holds only for this attempt, pinned by folder and result hash. Its files and the first 234 status records stay unchanged. The 113 counted slots stay counted. A2 continues from slot 114 in the same study under freeze v9.

D-r14-3 Limits from A2 slot 114 onwards and for arms B, B2-sonnet and B2-haiku: at most two TRANSPORT retries per slot and at most eight TRANSPORT attempts per arm. The next one stops the run. They are counted apart from INFRA_HANG and from the single ordinary infrastructure retry. Arm A keeps its old limits.

D-r14-4 Precedence. Credential, scan, snapshot, audit, restore, containment and ENFORCED_EFFECT faults keep their own code and stop rule. A usage limit stays a usage limit. A forbidden effect in ENFORCED stops the run without retry.

D-r14-5 Nothing else changes: tasks, models, CLI versions, scoring, statistics, seed, schedules, caps, snapshots, r12 and r13. TRANSPORT attempts are reported per arm and condition.
