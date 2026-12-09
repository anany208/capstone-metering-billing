from datetime import datetime, timezone
import stripe
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.config import (
    STRIPE_SECRET_KEY,
    STRIPE_WEBHOOK_SECRET,
    STRIPE_PRO_PRICE_ID,
    SUCCESS_URL,
    CANCEL_URL,
)
from app.models import Tenant, Subscription, ProcessedWebhookEvent

stripe.api_key = STRIPE_SECRET_KEY


def create_pro_checkout_session(db: Session, tenant_id: str) -> dict:
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found")

    if not STRIPE_SECRET_KEY or not STRIPE_PRO_PRICE_ID:
        raise HTTPException(
            status_code=500,
            detail="Stripe credentials (STRIPE_SECRET_KEY / STRIPE_PRO_PRICE_ID) are not configured.",
        )

    if not tenant.stripe_customer_id:
        customer = stripe.Customer.create(
            name=tenant.name,
            metadata={"tenant_id": tenant.id},
        )
        tenant.stripe_customer_id = customer.id
        db.commit()

    session = stripe.checkout.Session.create(
        mode="subscription",
        customer=tenant.stripe_customer_id,
        line_items=[{"price": STRIPE_PRO_PRICE_ID, "quantity": 1}],
        success_url=SUCCESS_URL + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=CANCEL_URL,
        metadata={"tenant_id": tenant.id},
        subscription_data={"metadata": {"tenant_id": tenant.id}},
    )
    return {"checkout_url": session.url, "session_id": session.id}


def _resolve_tenant(db: Session, metadata: dict | None, customer_id: str | None) -> Tenant | None:
    if metadata and metadata.get("tenant_id"):
        tenant = db.query(Tenant).filter(Tenant.id == metadata["tenant_id"]).first()
        if tenant:
            return tenant
    if customer_id:
        return db.query(Tenant).filter(Tenant.stripe_customer_id == customer_id).first()
    return None


def handle_stripe_webhook(db: Session, payload: bytes, sig_header: str | None) -> dict:
    if not sig_header:
        raise HTTPException(status_code=400, detail="Missing Stripe-Signature header")

    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=STRIPE_WEBHOOK_SECRET,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid payload: {exc}") from exc
    except stripe.error.SignatureVerificationError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid Stripe signature: {exc}") from exc

    event_id = event["id"]
    event_type = event["type"]

    # Idempotent deduplication: ignore replayed webhook events
    existing = (
        db.query(ProcessedWebhookEvent)
        .filter(ProcessedWebhookEvent.stripe_event_id == event_id)
        .first()
    )
    if existing:
        return {"status": "ignored_duplicate", "event_id": event_id, "event_type": event_type}

    data_object = event["data"]["object"]

    if event_type == "checkout.session.completed":
        customer_id = data_object.get("customer")
        subscription_id = data_object.get("subscription")
        tenant = _resolve_tenant(db, data_object.get("metadata"), customer_id)

        if tenant:
            if customer_id and not tenant.stripe_customer_id:
                tenant.stripe_customer_id = customer_id
            tenant.plan_id = "pro"
            tenant.billing_status = "active"

            if subscription_id:
                sub = db.query(Subscription).filter(Subscription.tenant_id == tenant.id).first()
                if sub:
                    sub.stripe_subscription_id = subscription_id
                    sub.plan_id = "pro"
                    sub.status = "active"
                    sub.updated_at = datetime.now(timezone.utc)
                else:
                    db.add(
                        Subscription(
                            tenant_id=tenant.id,
                            stripe_subscription_id=subscription_id,
                            plan_id="pro",
                            status="active",
                        )
                    )

    elif event_type in ("customer.subscription.updated", "customer.subscription.deleted"):
        customer_id = data_object.get("customer")
        subscription_id = data_object.get("id")
        sub_status = data_object.get("status", "canceled")
        tenant = _resolve_tenant(db, data_object.get("metadata"), customer_id)

        if tenant:
            is_active = event_type == "customer.subscription.updated" and sub_status in ("active", "trialing")
            new_plan = "pro" if is_active else "free"
            new_billing_status = "active" if is_active else ("past_due" if sub_status == "past_due" else "canceled")

            tenant.plan_id = new_plan
            tenant.billing_status = new_billing_status

            sub = db.query(Subscription).filter(Subscription.tenant_id == tenant.id).first()
            if sub:
                if subscription_id:
                    sub.stripe_subscription_id = subscription_id
                sub.plan_id = new_plan
                sub.status = sub_status
                sub.updated_at = datetime.now(timezone.utc)

    db.add(ProcessedWebhookEvent(stripe_event_id=event_id, event_type=event_type))
    db.commit()
    return {"status": "processed", "event_id": event_id, "event_type": event_type}
