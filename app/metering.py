import logging
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models import Tenant, Plan, UsageEvent
from app.schemas import GenerateRequest
from app.config import settings

logger = logging.getLogger("billing.metering")


def calculate_cost_microcents(
    api_calls: int,
    input_tokens: int,
    cached_input_tokens: int,
    output_tokens: int,
    reasoning_tokens: int,
) -> int:
    fresh_input_tokens = input_tokens - cached_input_tokens
    billable_output_tokens = output_tokens + reasoning_tokens

    call_cost = api_calls * settings.COST_PER_API_CALL_MICROCENTS
    fresh_input_cost = (fresh_input_tokens *
                        settings.INPUT_TOKEN_PER_1M_MICROCENTS) // 1_000_000
    cached_input_cost = (cached_input_tokens *
                         settings.CACHED_INPUT_PER_1M_MICROCENTS) // 1_000_000
    output_cost = (billable_output_tokens *
                   settings.OUTPUT_TOKEN_PER_1M_MICROCENTS) // 1_000_000

    return call_cost + fresh_input_cost + cached_input_cost + output_cost


def get_monthly_usage(db: Session, tenant_id: str):
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    totals = (
        db.query(
            func.coalesce(func.sum(UsageEvent.api_calls), 0),
            func.coalesce(func.sum(UsageEvent.total_tokens), 0),
            func.coalesce(func.sum(UsageEvent.cost_microcents), 0),
        )
        .filter(UsageEvent.tenant_id == tenant_id, UsageEvent.created_at >= month_start)
        .one()
    )
    return int(totals[0]), int(totals[1]), int(totals[2])


def check_quota_alerts_background(tenant_id: str, used_calls: int, call_limit: int, used_tokens: int, token_limit: int):
    # Background job (Shared Requirement #3): logs 80% / 100% quota threshold alerts off request path
    call_pct = (used_calls / call_limit) * 100 if call_limit else 0
    token_pct = (used_tokens / token_limit) * 100 if token_limit else 0
    if call_pct >= 80 or token_pct >= 80:
        logger.warning(
            f"[ALERT] Tenant '{tenant_id}' reached high usage: calls={call_pct:.1f}%, tokens={token_pct:.1f}%"
        )


def record_usage_and_generate(db: Session, req: GenerateRequest, idempotency_key: str) -> dict:
    # 1. Idempotency check FIRST
    existing = (
        db.query(UsageEvent)
        .filter(UsageEvent.tenant_id == req.tenant_id, UsageEvent.idempotency_key == idempotency_key)
        .first()
    )
    if existing:
        replayed_resp = dict(existing.response_snapshot)
        replayed_resp["replayed"] = True
        return replayed_resp

    # 2. Fetch tenant & plan
    tenant = db.query(Tenant).filter(Tenant.id == req.tenant_id).first()
    if not tenant:
        raise HTTPException(
            status_code=404, detail=f"Tenant '{req.tenant_id}' not found")

    if tenant.billing_status != "active":
        raise HTTPException(
            status_code=402,
            detail=f"Payment required: tenant billing status is '{tenant.billing_status}'. Please update payment or upgrade plan."
        )

    plan = db.query(Plan).filter(Plan.id == tenant.plan_id).first()

    # 3. Quota enforcement BEFORE recording
    used_calls, used_tokens, _ = get_monthly_usage(db, tenant.id)
    incoming_tokens = req.input_tokens + req.output_tokens + req.reasoning_tokens

    if used_calls + 1 > plan.monthly_api_call_limit:
        raise HTTPException(
            status_code=429,
            detail=f"Monthly API call quota exceeded ({used_calls}/{plan.monthly_api_call_limit} calls used). Upgrade to Pro.",
            headers={"Retry-After": "86400"},
        )

    if used_tokens + incoming_tokens > plan.monthly_token_limit:
        raise HTTPException(
            status_code=429,
            detail=f"Monthly AI token quota exceeded ({used_tokens}/{plan.monthly_token_limit} tokens used, requested {incoming_tokens}). Upgrade to Pro.",
            headers={"Retry-After": "86400"},
        )

    # 4. Money math calculation
    cost_microcents = calculate_cost_microcents(
        api_calls=1,
        input_tokens=req.input_tokens,
        cached_input_tokens=req.cached_input_tokens,
        output_tokens=req.output_tokens,
        reasoning_tokens=req.reasoning_tokens,
    )

    event = UsageEvent(
        tenant_id=tenant.id,
        idempotency_key=idempotency_key,
        api_calls=1,
        input_tokens=req.input_tokens,
        cached_input_tokens=req.cached_input_tokens,
        output_tokens=req.output_tokens,
        reasoning_tokens=req.reasoning_tokens,
        total_tokens=incoming_tokens,
        cost_microcents=cost_microcents,
        response_snapshot={},
    )
    db.add(event)
    db.flush()

    snapshot = {
        "event_id": event.id,
        "tenant_id": tenant.id,
        "idempotency_key": idempotency_key,
        "replayed": False,
        "output_text": f"Simulated AI response for: {req.prompt[:40]}",
        "tokens_billed": {
            "fresh_input_tokens": req.input_tokens - req.cached_input_tokens,
            "cached_input_tokens": req.cached_input_tokens,
            "billable_output_tokens": req.output_tokens + req.reasoning_tokens,
            "total_tokens": incoming_tokens,
        },
        "cost_microcents": cost_microcents,
        "cost_usd": round(cost_microcents / 100_000_000, 6),
    }
    event.response_snapshot = snapshot

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        race_existing = (
            db.query(UsageEvent)
            .filter(UsageEvent.tenant_id == req.tenant_id, UsageEvent.idempotency_key == idempotency_key)
            .first()
        )
        replayed_resp = dict(race_existing.response_snapshot)
        replayed_resp["replayed"] = True
        return replayed_resp

    return snapshot
