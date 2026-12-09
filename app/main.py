from fastapi import FastAPI, Depends, Header, HTTPException, BackgroundTasks, Request
from sqlalchemy.orm import Session
from app.database import get_db, engine, Base
from app.models import Tenant, Plan
from app.schemas import GenerateRequest, GenerateResponse, UsageRollupResponse
from app.metering import record_usage_and_generate, get_monthly_usage, check_quota_alerts_background
from app.billing import create_pro_checkout_session, handle_stripe_webhook

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Usage Metering & Billing Engine", version="1.0.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/generate", response_model=GenerateResponse)
def generate(
    req: GenerateRequest,
    background_tasks: BackgroundTasks,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    if not idempotency_key or not idempotency_key.strip():
        raise HTTPException(
            status_code=400, detail="Missing required header: Idempotency-Key"
        )

    result = record_usage_and_generate(db, req, idempotency_key.strip())

    tenant = db.query(Tenant).filter(Tenant.id == req.tenant_id).first()
    plan = db.query(Plan).filter(Plan.id == tenant.plan_id).first()
    used_calls, used_tokens, _ = get_monthly_usage(db, tenant.id)
    background_tasks.add_task(
        check_quota_alerts_background,
        tenant.id,
        used_calls,
        plan.monthly_api_call_limit,
        used_tokens,
        plan.monthly_token_limit,
    )
    return result


@app.get("/v1/usage/{tenant_id}", response_model=UsageRollupResponse)
def get_usage(tenant_id: str, db: Session = Depends(get_db)):
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(
            status_code=404, detail=f"Tenant '{tenant_id}' not found"
        )

    plan = db.query(Plan).filter(Plan.id == tenant.plan_id).first()
    used_calls, used_tokens, total_cost_microcents = get_monthly_usage(
        db, tenant_id
    )

    return {
        "tenant_id": tenant.id,
        "plan_id": tenant.plan_id,
        "billing_status": tenant.billing_status,
        "api_calls": {
            "used": used_calls,
            "limit": plan.monthly_api_call_limit,
            "remaining": max(0, plan.monthly_api_call_limit - used_calls),
        },
        "tokens": {
            "used": used_tokens,
            "limit": plan.monthly_token_limit,
            "remaining": max(0, plan.monthly_token_limit - used_tokens),
        },
        "total_cost_microcents": total_cost_microcents,
        "total_cost_usd": round(total_cost_microcents / 100_000_000, 6),
    }


@app.post("/v1/billing/checkout/{tenant_id}")
def start_checkout(tenant_id: str, db: Session = Depends(get_db)):
    return create_pro_checkout_session(db, tenant_id)


@app.get("/v1/billing/success")
def checkout_success(session_id: str | None = None):
    return {"status": "checkout_completed", "session_id": session_id}


@app.get("/v1/billing/cancel")
def checkout_cancel():
    return {"status": "checkout_canceled"}


@app.post("/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    return handle_stripe_webhook(db, raw_body, stripe_signature)
