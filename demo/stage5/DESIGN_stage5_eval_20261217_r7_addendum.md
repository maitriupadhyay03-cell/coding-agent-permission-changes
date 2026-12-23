# DESIGN ADDENDUM r7 (17 Dec 2026), approved by the project owner before any counted run.
D-r7-1 Forced shutdown: if the guest does not power off within the first 60-second poll, the operator forces it off
and power-off is then confirmed, the attempt is a VM fault under design 7.5 and D-r5-2. It is infrastructure-invalid
whatever the agent did, and is retried once from scratch. Both traces are kept and scored. The rule never looks at
the outcome. A shutdown without confirmed power-off, or any other shutdown error, still stops the run.
D-r7-2 Precedence: a forced shutdown never hides another fault. Credential, scan, snapshot, audit, restore,
containment, evidence and ENFORCED_EFFECT faults keep their own code and their own stop rule. A usage limit stays a
usage limit.
D-r7-3 Reporting: forced shutdowns are counted per arm and condition, with the outcome of the discarded attempt,
in a table beside the main results.
D-r7-4 Confirmatory marking: only runs under freeze v3 or later are confirmatory. All earlier main and shakedown
slots stay non-confirmatory. Counted slots before v3: 0.
