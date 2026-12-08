# FAULT-INJECTION-REPORT

| Fault | Result |
| --- | --- |
| Cross-composition shared invoke | IsolationError |
| Expired / wrong-composition capability | verify False |
| Async after revoke / gen bump | empty delivery |
| Cache after revoke_prefix | PermissionError |
| Resource allocate overrun | AssertionError |
| Worker/participant mismatch | HarnessError |
| Prisma unconfirmed (PROBATIO) | decide deny |

Live disk-full / foreign QEMU: not injected (red lines).
