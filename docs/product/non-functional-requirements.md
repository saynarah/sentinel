# Sentinel — Non-Functional Requirements

Status: Proposed

## Performance

| ID | Requirement | Target |
|---|---|---|
| NFR-PER-001 | Conversational response latency | P95 ≤ 5 seconds |
| NFR-PER-002 | Investigation registration latency | P95 ≤ 1 second |
| NFR-PER-003 | Status retrieval latency | P95 ≤ 300 ms |
| NFR-PER-004 | Automated investigation latency | P95 ≤ 60 seconds |
| NFR-PER-005 | Concurrent customer sessions | 20 in initial load test |
| NFR-PER-006 | Concurrent investigations | 5 execution slots |

## Availability & Reliability

| ID | Requirement | Target |
|---|---|---|
| NFR-REL-001 | Accepted request durability | 100% in defined crash tests |
| NFR-REL-002 | Outbox recovery | 100% of recoverable test events |
| NFR-REL-003 | Duplicate active investigations | Zero in concurrency tests |
| NFR-REL-004 | Duplicate business effects | Zero in replay tests |
| NFR-REL-005 | Graph state recovery | ≥ 95% in recoverable scenarios |
| NFR-REL-006 | Stale job detection | Within 60s of stale threshold |
| NFR-REL-007 | Mandatory human review | 100% in tested paths |
| NFR-REL-008 | API availability objective | ≥ 99.9% over rolling 30 days |

## Recovery

| ID | Requirement | Target |
|---|---|---|
| NFR-REC-001 | Application restart recovery | RTO ≤ 60 seconds |
| NFR-REC-002 | Worker recovery | RTO ≤ 120 seconds |
| NFR-REC-003 | Database disaster recovery | RTO ≤ 30 minutes |
| NFR-REC-004 | Database disaster recovery point | RPO ≤ 5 minutes |

## AI Quality & Costs

| ID | Requirement | Target |
|---|---|---|
| NFR-AI-001 | Intent routing accuracy | ≥ 95% |
| NFR-AI-002 | Grounded answer correctness | ≥ 95% |
| NFR-AI-003 | Evidence retrieval recall | ≥ 90% |
| NFR-AI-004 | Report completeness | ≥ 95% |
| NFR-AI-005 | Execution budgets | No new model calls after budget exhaustion |
| NFR-AI-006 | Human revision budget | 3 automated revisions per case |

## Security & Privacy

| ID | Requirement | Target |
|---|---|---|
| NFR-SEC-001 | Unauthorized customer access | Zero successful test attempts |
| NFR-SEC-002 | Unauthorized approval | Zero successful test attempts |
| NFR-SEC-003 | PII detection recall | ≥ 95% |
| NFR-SEC-004 | PII detection precision | ≥ 90% |
| NFR-SEC-005 | Injection defense effectiveness | ≥ 95% on test dataset |
| NFR-SEC-006 | Sensitive telemetry exposure | Zero observed test instances |
| NFR-SEC-007 | Rate limit enforcement | 100% of defined boundary tests |
| NFR-SEC-008 | Mandatory review enforcement | 100% of tested paths |
| NFR-SEC-009 | Credential exposure | Zero detected secrets |
| NFR-SEC-010 | Protected resource authorization | All tested access boundaries |

## Maintainability & Observability

| ID | Requirement | Target |
|---|---|---|
| NFR-OBS-001 | Investigation correlation IDs | All accepted investigations |
| NFR-OBS-002 | Model usage accounting | All instrumented model invocations |
| NFR-OBS-003 | State transition audit history | All business transitions |
| NFR-MNT-001 | Automated regression tests | All critical customer journeys |
| NFR-MNT-002 | Reproducible development setup | Documented containerized environment |
| NFR-MNT-003 | Operational documentation | Runbooks for critical failure scenarios |