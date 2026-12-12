# Sentinel — Functional Requirements

## Conversational Banking

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | Accept authenticated natural language customer requests | P0 |
| FR-002 | Classify customer intent and select the appropriate workflow | P0 |
| FR-003 | Maintain conversation context across multiple turns | P0 |
| FR-004 | Request clarification when customer intent or transaction identity is ambiguous | P0 |
| FR-005 | Retrieve authorized customer context from internal APIs | P0 |
| FR-006 | Generate grounded answers using banking knowledge retrieval | P1 |
| FR-007 | Calculate transaction summaries using deterministic tools | P1 |
| FR-008 | Support escalation to customer support | P2 |

## Investigation Management

| ID | Requirement | Priority |
|---|---|---|
| FR-009 | Identify the transaction associated with an investigation request | P0 |
| FR-010 | Obtain explicit customer confirmation before case creation | P0 |
| FR-011 | Create and persist a unique investigation record | P0 |
| FR-012 | Prevent duplicate active investigations | P0 |
| FR-013 | Schedule investigations for asynchronous execution | P0 |
| FR-014 | Expose investigation status to authorized users | P0 |
| FR-015 | Validate and persist business state transitions | P0 |

## Agentic Investigation

| ID | Requirement | Priority |
|---|---|---|
| FR-016 | Generate a bounded investigation plan | P0 |
| FR-017 | Delegate tasks to specialized agents | P0 |
| FR-018 | Execute independent investigation tasks concurrently | P1 |
| FR-019 | Collect evidence from authorized banking services | P0 |
| FR-020 | Retrieve applicable internal policies | P0 |
| FR-021 | Consolidate evidence into a structured report | P0 |
| FR-022 | Identify insufficient or conflicting evidence | P0 |
| FR-023 | Persist and recover investigation graph state | P0 |
| FR-024 | Retry eligible failed operations within configured limits | P1 |

## Human Review & Governance

| ID | Requirement | Priority |
|---|---|---|
| FR-025 | Pause investigations for mandatory human review | P0 |
| FR-026 | Allow authorized analysts to approve, reject or request revisions | P0 |
| FR-027 | Resume workflows following valid human decisions | P0 |
| FR-028 | Record human decisions and investigation events | P0 |
| FR-029 | Publish an approved customer-facing outcome | P0 |

## Operations & Monitoring

| ID | Requirement | Priority |
|---|---|---|
| FR-030 | Associate executions with correlation identifiers | P1 |
| FR-031 | Record sanitized execution logs and traces | P0 |
| FR-032 | Collect latency, token usage and cost metrics | P1 |
| FR-033 | Expose application health and operational metrics | P1 |
| FR-034 | Allow controlled recovery of eligible failed investigations | P1 |