# Intake Brief

Purpose: frame the migration before any code reading. Gate G0 blocks Phase 1 until every section is filled and every `<placeholder>` replaced.

## System Boundary
- System name: <system name>
- In scope: <what is included>
- Out of scope: <explicit exclusions>
- External dependencies: <BDD, APIs, files, queues>

## Service Continuity
- Availability requirement: <uptime target>
- Forbidden windows: <peaks, closings, payroll runs>
- Tolerated interruption: <minutes or none>

## Target Stack
- Current stack: <stack>
- Target stack: <target>
- Equivalence level: <strict iso-functional or documented tolerance>

## Domain Owners
| Domain | Owner | Validation role |
| --- | --- | --- |
| <domain> | <owner> | approves quirks and parity |

## Secrets Policy
- Secrets are never copied into a deliverable: <yes or no>
- Redaction tool used: `scripts/legacy-scan.py`
- Escalation contact for an exposed secret: <contact>

## Success Criteria
- <measurable criterion 1>
- <measurable criterion 2>

Done when: every placeholder is replaced, one owner is named per domain, and constraints are validated by a human.
