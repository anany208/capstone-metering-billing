# Build Log

## Phase 1: Project Setup & Architecture

- **What I did**: Initialized repository, designed multi-tenant PostgreSQL schema using integer micro-cents for money math, and wrote `DESIGN.md` and `capstone.yaml`.
- **AI Assistance**: Used AI to structure the initial folder layout and verify required capstone manifest fields.
- **Adjustments Made**: Enforced composite uniqueness on `(tenant_id, idempotency_key)` so different tenants can independently use the same key format without collision.

## Phase 2: Metering, Quota Enforcement & Idempotency

- **What I did**: Implemented micro-cent token pricing (`fresh_input`, `cached_input`, `output`), quota enforcement (`429 Too Many Requests` when free/pro limits are exceeded), and atomic idempotency deduplication on `(tenant_id, idempotency_key)` in `app/metering.py` and `app/main.py`.
- **AI Assistance**: Used AI to structure micro-cent arithmetic and idempotency replay responses (`replayed: true` without double-charging).
- **Adjustments Made**: Unified `Settings` in `app/config.py` so both database/metering modules and Stripe billing modules read from a single configuration object.

## Phase 3: Stripe Sandbox Integration & Webhooks

- **What I did**: Connected Stripe Sandbox (`Pro Tier`, `$20.00 USD/month`), implemented `POST /v1/billing/checkout/{tenant_id}` and `POST /webhooks/stripe` in `app/billing.py`, and tested live webhook forwarding via Stripe CLI.
- **AI Assistance**: Used AI to structure `stripe.Webhook.construct_event` signature verification and event routing for `checkout.session.completed`, `customer.subscription.updated`, and `customer.subscription.deleted`.
- **Adjustments Made**: Added primary-key deduplication via `stripe_webhook_events` so duplicate webhook deliveries (`stripe events resend`) return `200 OK` without double-applying plan changes.

## Phase 4: Verification Probes & Documentation

- **What I did**: Executed all 4 verification probes (idempotency replay, quota `429` enforcement, live `Free -> Pro` Stripe Checkout upgrade on `tenant_demo`, and `400 Bad Request` rejection on forged webhook signatures) and recorded transcripts in `EVIDENCE.md`.
- **AI Assistance**: Used AI to organize verification transcripts and review repository deliverables (`EVIDENCE.md`, `capstone.yaml`, `BUILDLOG.md`, `README.md`).
- **Adjustments Made**: Verified `.gitignore` excludes `.env`, `.venv/`, and local SQLite `*.db` files before pushing to GitHub.
