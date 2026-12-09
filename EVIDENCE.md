# Evidence & Verification Proofs

This document provides verifiable execution outputs for every requirement in Section 6 of the Capstone Brief.

---

## 1. Metering & Idempotency

- [x] A billable action creates exactly one usage event, even under retries — deduplicated by idempotency key.
- [x] Proof in `EVIDENCE.md` that double-counting cannot happen: a transcript of the same request sent twice.

**Transcript (First Request vs. Retried Request with `Idempotency-Key: req-proof-01`):**

```text
# Request 1:
{"event_id":2,"tenant_id":"tenant_demo","idempotency_key":"req-proof-01","replayed":false,"output_text":"Simulated AI response for: Hello world","tokens_billed":{"fresh_input_tokens":600,"cached_input_tokens":400,"billable_output_tokens":300,"total_tokens":1300},"cost_microcents":385000,"cost_usd":0.00385}

# Request 2 (Exact retry with same Idempotency-Key):
{"event_id":2,"tenant_id":"tenant_demo","idempotency_key":"req-proof-01","replayed":true,"output_text":"Simulated AI response for: Hello world","tokens_billed":{"fresh_input_tokens":600,"cached_input_tokens":400,"billable_output_tokens":300,"total_tokens":1300},"cost_microcents":385000,"cost_usd":0.00385}
```

---

## 3. Stripe Checkout Subscription Upgrade (`Free` -> `Pro`)

- [x] Real Stripe Sandbox Checkout session created and completed with test card `4242 4242 4242 4242`.
- [x] Webhook `checkout.session.completed` (`evt_1Ukgp8Qvddl8uT5eHTj3lN9N`) and `customer.subscription.updated` (`evt_1Ukgp9Qvddl8uT5eUGb2V5ai`) upgraded `tenant_demo` from `free` to `pro` (`prod_Vm3JrS2SuCzBlV` / `$20.00 USD/month`).

**Verified Output (`GET /v1/usage/tenant_demo` after Checkout):**

```json
{
  "tenant_id": "tenant_demo",
  "plan_id": "pro",
  "billing_status": "active",
  "api_calls": { "used": 0, "limit": 50000, "remaining": 50000 },
  "tokens": { "used": 0, "limit": 5000000, "remaining": 5000000 },
  "total_cost_microcents": 0,
  "total_cost_usd": 0.0
}
```
