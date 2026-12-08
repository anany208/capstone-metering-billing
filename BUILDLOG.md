# Build Log

## Phase 1: Project Setup & Architecture

- **What I did**: Initialized repository, designed multi-tenant PostgreSQL schema using integer micro-cents for money math, and wrote `DESIGN.md` and `capstone.yaml`.
- **AI Assistance**: Used AI to structure the initial folder layout and verify required capstone manifest fields.
- **Adjustments Made**: Enforced composite uniqueness on `(tenant_id, idempotency_key)` so different tenants can independently use the same key format without collision.
