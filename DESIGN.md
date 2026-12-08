# Design Document: Usage Metering & Billing Engine

## 1. Problem Statement

Multi-tenant SaaS applications require accurate usage metering, hard quota enforcement, deterministic token cost calculation, and reliable subscription state synchronization without double-counting retries or webhook replays.

## 2. Data Model (PostgreSQL)

- **plans**: `id` (`free`, `pro`), `name`, `monthly_api_call_limit`, `monthly_token_limit`, `stripe_price_id`
- **tenants**: `id`, `name`, `plan_id`, `stripe_customer_id`, `billing_status` (`active`, `past_due`, `canceled`)
- **subscriptions**: `id`, `tenant_id`, `stripe_subscription_id` (unique), `plan_id`, `status`, `current_period_start`, `current_period_end`
- **usage_events**: `id`, `tenant_id`, `idempotency_key` (unique per tenant), `event_type`, `input_tokens`, `cached_input_tokens`, `output_tokens`, `reasoning_tokens`, `cost_microcents`, `response_snapshot` (JSONB), `created_at`
- **processed_webhook_events**: `stripe_event_id` (PK), `event_type`, `processed_at`

## 3. API Surface

- `POST /v1/generate` — Billable endpoint requiring `Idempotency-Key` header; enforces plan quotas (`402` / `429`) and records usage.
- `GET /v1/usage/{tenant_id}` — Returns monthly usage rollup (`used`, `limit`, `total_cost_microcents`, `total_cost_usd`).
- `POST /v1/billing/checkout` — Creates a Stripe Checkout session (test mode) to upgrade a tenant to Pro.
- `POST /webhooks/stripe` — Verifies `Stripe-Signature` (`400` on invalid), deduplicates events, and syncs tenant plan/status.

## 4. Layer Architecture

`HTTP Layer (FastAPI Routers & Pydantic Schemas)` -> `Service Layer (MeterService & StripeService)` -> `Data Layer (SQLAlchemy Models & PostgreSQL)`

## 5. Explicit Non-Goal

Mid-cycle subscription proration and automated PDF invoice generation are out of scope for v1.
