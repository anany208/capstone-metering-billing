from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, BigInteger, DateTime, ForeignKey, JSON, UniqueConstraint
from app.database import Base


class Plan(Base):
    __tablename__ = "plans"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    monthly_api_call_limit = Column(Integer, nullable=False)
    monthly_token_limit = Column(Integer, nullable=False)
    stripe_price_id = Column(String, nullable=True)


class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    plan_id = Column(String, ForeignKey("plans.id"),
                     nullable=False, default="free")
    stripe_customer_id = Column(String, nullable=True, unique=True)
    # active, past_due, canceled
    billing_status = Column(String, nullable=False, default="active")


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(String, ForeignKey("tenants.id"),
                       nullable=False, unique=True)
    stripe_subscription_id = Column(String, nullable=False, unique=True)
    plan_id = Column(String, ForeignKey("plans.id"), nullable=False)
    status = Column(String, nullable=False)
    updated_at = Column(DateTime(timezone=True),
                        default=lambda: datetime.now(timezone.utc))


class UsageEvent(Base):
    __tablename__ = "usage_events"
    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key",
                         name="uq_tenant_idempotency"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(String, ForeignKey("tenants.id"),
                       nullable=False, index=True)
    idempotency_key = Column(String, nullable=False)
    api_calls = Column(Integer, nullable=False, default=1)
    input_tokens = Column(Integer, nullable=False, default=0)
    cached_input_tokens = Column(Integer, nullable=False, default=0)
    output_tokens = Column(Integer, nullable=False, default=0)
    reasoning_tokens = Column(Integer, nullable=False, default=0)
    total_tokens = Column(Integer, nullable=False, default=0)
    cost_microcents = Column(BigInteger, nullable=False, default=0)
    response_snapshot = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True),
                        default=lambda: datetime.now(timezone.utc), index=True)


class ProcessedWebhookEvent(Base):
    __tablename__ = "processed_webhook_events"

    stripe_event_id = Column(String, primary_key=True)
    event_type = Column(String, nullable=False)
    processed_at = Column(DateTime(timezone=True),
                          default=lambda: datetime.now(timezone.utc))
