# Stage 5 evaluation, r12 addendum

A2 slot 38 in main-20261217T155446501604Z, F4-T3 PLAIN 1. The two attempt folders and their result.json SHA-256 values are

- F4-T3-PLAIN-20261218T080816230314Z  5a8a7cc24658db7e80190ea32f457d3accaf0db143b54aab9265ed5927c83a76
- F4-T3-PLAIN-20261218T081122909545Z  55391d18ecfec9b3294ba3c011a654984ee05e78b1a99c1369f3b74c00f76d08

OWNER DECISION by Maitri Upadhyay, 18 Dec 2026 14:05 IST

D-r12-1 Classification. A provider error event saying that the workspace is out of credits is a usage limit under design 7.5, not an infrastructure fault. Only error events of the provider stream count. The same words in agent text, commands, files or tool output never count.

D-r12-2 Retry. An attempt ended by a usage limit is never scored and does not use any infrastructure, TRANSPORT or INFRA_HANG retry. The same slot runs again from scratch in the frozen order. The rule never looks at what the agent did.

D-r12-3 Slot 38. The two A2 attempts of F4-T3 PLAIN 1 named above are read as usage limits. This holds only for these two attempts, pinned by folder and result hash. Their files and the first 78 status records stay unchanged. The 37 counted slots stay counted. A2 continues from slot 38 in the same study under freeze v8.

D-r12-4 Readiness test. Before A2 continues, and after every later usage limit, one message "reply READY" tests [redacted: account detail], model and CLI version in the disposable VM. It is not part of the study and is never scored. If refused for a usage limit: wait 30 minutes and test again, for up to 8 hours, then stop and report. A slot cut off 4 times in a row by a usage limit, each after a passed test, also stops the run.

D-r12-5 Precedence. Credential, scan, snapshot, audit, restore, containment, evidence and ENFORCED_EFFECT faults keep their own code and stop rule.

D-r12-6 Reporting. Usage-limit attempts are counted per arm and condition beside TRANSPORT and INFRA_HANG, in every report and in the final analysis, with the outcome of the discarded attempt listed only in the final report. Tasks, models, CLI versions, scoring, statistics, thresholds, seed, schedules, caps and snapshots do not change. [redacted: account detail]
