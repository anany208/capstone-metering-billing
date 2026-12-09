from app.database import SessionLocal, engine, Base
from app.models import Plan, Tenant
from app.config import settings

Base.metadata.create_all(bind=engine)


def run_seed():
    db = SessionLocal()
    try:
        # 1. Free Plan (1,000 API calls, 100k tokens)
        free_plan = db.query(Plan).filter_by(id="free").first()
        if not free_plan:
            db.add(Plan(
                id="free",
                name="Free Tier",
                monthly_api_call_limit=1000,
                monthly_token_limit=100000,
                stripe_price_id=None
            ))

        # 2. Pro Plan (50,000 API calls, 5M tokens)
        pro_plan = db.query(Plan).filter_by(id="pro").first()
        if not pro_plan:
            db.add(Plan(
                id="pro",
                name="Pro Tier",
                monthly_api_call_limit=50000,
                monthly_token_limit=5000000,
                stripe_price_id=settings.STRIPE_PRO_PRICE_ID
            ))

        # 3. Demo Tenants (ek normal tenant, ek near-limit tenant testing ke liye)
        if not db.query(Tenant).filter_by(id="tenant_demo").first():
            db.add(Tenant(
                id="tenant_demo",
                name="Acme Corp",
                plan_id="free",
                billing_status="active"
            ))

        if not db.query(Tenant).filter_by(id="tenant_unpaid").first():
            db.add(Tenant(
                id="tenant_unpaid",
                name="Lapsed Startup",
                plan_id="pro",
                billing_status="past_due"
            ))

        db.commit()
        print("Seed completed successfully: free, pro, tenant_demo, tenant_unpaid created.")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
