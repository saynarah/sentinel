# Sentinel — System Architecture

**Version:** 0.1  
**Status:** Proposed architecture baseline  
**Organization:** Nova Financial (fictional)

## 1. System Overview

Sentinel is an agentic banking intelligence platform supporting personalized conversational banking assistance and asynchronous financial risk investigations.

The platform integrates with simulated corporate banking services and supports mandatory human oversight.

## 2. Architectural Style

The application adopts a modular monolith with separate API, worker, publisher and reconciliation runtime processes.

Corporate banking services remain outside Sentinel's application ownership boundary.

## 3. Core Technologies

- Python and uv.
- FastAPI and Pydantic.
- LangChain and LangGraph.
- PostgreSQL, SQLAlchemy and Alembic.
- pgvector.
- Redis and Celery.
- LangSmith, Prometheus and Grafana.
- Docker Compose and GitHub Actions.
- AWS infrastructure for demonstration deployment.

## 4. Domain Boundaries

The application separates conversational banking, investigation management, human review, corporate integrations, knowledge retrieval, execution coordination, model invocation, security and observability.

## 5. Data Ownership

Nova Financial owns synthetic customer, account, transaction and banking product records.

Sentinel owns conversations, investigations, evidence, reports, review decisions, execution records, publication events and operational telemetry.

Corporate financial records are accessed through authorized API integrations.

## 6. Agentic Workflows

### Conversational Graph

Handles customer context, intent routing, personalized retrieval, transaction analysis, investigation registration and status inquiries.

### Investigation Graph

Handles bounded planning, specialized agents, parallel evidence collection, synthesis, report generation, evaluation, durable human review and targeted revisions.

## 7. Persistence

PostgreSQL business records are authoritative for investigation ownership, status, decisions and approved outcomes.

LangGraph checkpoints preserve graph execution state.

Conversation state, business state and execution state remain independent responsibilities.

## 8. Asynchronous Processing

Investigation registration and continuation requests use the Transactional Outbox Pattern.

Redis provides task transport, and Celery executes background operations.

Consumers support repeated delivery through idempotency, atomic claiming and conditional business transitions.

## 9. Recovery Architecture

Recovery uses reconciliation, worker heartbeats, renewable execution leases, fencing tokens, persistent checkpoints and bounded retry policies.

Expired execution owners must not commit authoritative business or checkpoint results.

## 10. Model Integration

The application uses a shared model gateway and provider adapters.

Model selection, timeouts, token reservations, cumulative budgets, data-handling policies and usage accounting are centrally managed.

## 11. Security

Security controls include JWT authentication, RBAC, resource-level authorization, tool permissions, rate limiting, PII protection, moderation, guardrails, private networking and secret management.

Human review and business authorization remain independent of model decisions.

## 12. Observability

The application captures structured logs, distributed traces, operational metrics, model usage and evaluation results.

Telemetry must exclude unnecessary sensitive information.

## 13. Deployment

Local development uses incremental Docker Compose infrastructure.

The proposed cloud architecture includes AWS VPC, EC2, Application Load Balancer, WAF and Secrets Manager, with managed database and broker services evaluated according to cost and operational requirements.

## 14. Architecture Decisions

Major decisions are documented through ADR-001 to ADR-015 and validated through automated testing, benchmarks, security evaluations and failure-injection experiments.

## 15. Limitations

Sentinel is an independent portfolio simulation using synthetic financial data.

The proposed architecture does not establish contractual availability guarantees, regulatory certification or banking production readiness.

All implementation-dependent guarantees remain subject to validation.