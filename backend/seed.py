"""Seed script — run with: python seed.py"""
import asyncio
import uuid
from datetime import datetime, timedelta, timezone, date

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.core.database import Base
from app.models.role import Role
from app.models.user import User
from app.models.campaign import Campaign
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.task import Task
from app.models.message import Channel, ChannelMember


async def seed() -> None:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    session_maker = async_sessionmaker(bind=engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_maker() as db:
        # ------------------------------------------------------------------
        # Roles
        # ------------------------------------------------------------------
        roles_data = [
            {"name": "Telecaller", "hierarchy_level": 1, "permissions": {}},
            {"name": "Marketing", "hierarchy_level": 1, "permissions": {}},
            {"name": "HR", "hierarchy_level": 2, "permissions": {}},
            {"name": "Accounts", "hierarchy_level": 2, "permissions": {}},
            {"name": "Admin", "hierarchy_level": 3, "permissions": {}},
            {"name": "Founder", "hierarchy_level": 4, "permissions": {}},
        ]
        role_map: dict[str, Role] = {}
        for rd in roles_data:
            existing = (await db.execute(select(Role).where(Role.name == rd["name"]))).scalar_one_or_none()
            if existing is None:
                r = Role(**rd, is_system_role=1)
                db.add(r)
                await db.flush()
                role_map[rd["name"]] = r
            else:
                role_map[rd["name"]] = existing
        await db.commit()

        # ------------------------------------------------------------------
        # Users
        # ------------------------------------------------------------------
        users_data = [
            {
                "email": "founder@tharamac.com",
                "password": "Founder@1234",
                "full_name": "Arjun Founder",
                "role": "Founder",
                "department": "Management",
                "employee_id": "EMP001",
            },
            {
                "email": "admin@tharamac.com",
                "password": "Admin@1234",
                "full_name": "Priya Admin",
                "role": "Admin",
                "department": "Operations",
                "employee_id": "EMP002",
                "manager_email": "founder@tharamac.com",
            },
            {
                "email": "hr@tharamac.com",
                "password": "Hr@1234",
                "full_name": "Kavitha HR",
                "role": "HR",
                "department": "HR",
                "employee_id": "EMP003",
                "manager_email": "admin@tharamac.com",
            },
            {
                "email": "accounts@tharamac.com",
                "password": "Accounts@1234",
                "full_name": "Rajan Accounts",
                "role": "Accounts",
                "department": "Finance",
                "employee_id": "EMP004",
                "manager_email": "admin@tharamac.com",
            },
            {
                "email": "telecaller@tharamac.com",
                "password": "Tele@1234",
                "full_name": "Meera Telecaller",
                "role": "Telecaller",
                "department": "Sales",
                "employee_id": "EMP005",
                "manager_email": "admin@tharamac.com",
            },
            {
                "email": "marketing@tharamac.com",
                "password": "Market@1234",
                "full_name": "Suresh Marketing",
                "role": "Marketing",
                "department": "Marketing",
                "employee_id": "EMP006",
                "manager_email": "admin@tharamac.com",
            },
        ]

        user_map: dict[str, User] = {}
        for ud in users_data:
            existing = (await db.execute(select(User).where(User.email == ud["email"]))).scalar_one_or_none()
            if existing is None:
                role = role_map[ud["role"]]
                manager = None
                if "manager_email" in ud:
                    manager = (await db.execute(select(User).where(User.email == ud["manager_email"]))).scalar_one_or_none()
                u = User(
                    email=ud["email"],
                    password_hash=hash_password(ud["password"]),
                    full_name=ud["full_name"],
                    role_id=role.id,
                    hierarchy_level=role.hierarchy_level,
                    department=ud.get("department"),
                    employee_id=ud.get("employee_id"),
                    manager_id=manager.id if manager else None,
                    status="active",
                )
                db.add(u)
                await db.flush()
                user_map[ud["email"]] = u
            else:
                user_map[ud["email"]] = existing
        await db.commit()

        telecaller = user_map["telecaller@tharamac.com"]
        marketing_user = user_map["marketing@tharamac.com"]
        accounts_user = user_map["accounts@tharamac.com"]
        admin_user = user_map["admin@tharamac.com"]

        # ------------------------------------------------------------------
        # Campaigns
        # ------------------------------------------------------------------
        campaigns_data = [
            {
                "name": "Q1 Google Ads Campaign",
                "description": "Google Ads for Q1 product launch",
                "channel": "google_ads",
                "budget": 50000,
                "spent": 12000,
                "status": "active",
                "target_leads": 100,
                "created_by": marketing_user.id,
            },
            {
                "name": "Facebook Lead Gen",
                "description": "Facebook campaign for lead generation",
                "channel": "facebook",
                "budget": 30000,
                "spent": 8500,
                "status": "active",
                "target_leads": 60,
                "created_by": marketing_user.id,
            },
        ]
        campaign_objs: list[Campaign] = []
        for cd in campaigns_data:
            existing = (await db.execute(select(Campaign).where(Campaign.name == cd["name"]))).scalar_one_or_none()
            if existing is None:
                c = Campaign(**cd)
                db.add(c)
                await db.flush()
                campaign_objs.append(c)
            else:
                campaign_objs.append(existing)
        await db.commit()

        # ------------------------------------------------------------------
        # Leads
        # ------------------------------------------------------------------
        now = datetime.now(timezone.utc)
        leads_data = [
            {
                "contact_name": "Rajesh Kumar",
                "company_name": "Infosys Ltd",
                "email": "rajesh@infosys.com",
                "phone": "9876543210",
                "source": "campaign",
                "status": "interested",
                "priority": "high",
                "campaign_id": campaign_objs[0].id,
                "assigned_to": telecaller.id,
                "created_by": telecaller.id,
                "next_follow_up": now + timedelta(days=1),
            },
            {
                "contact_name": "Anita Sharma",
                "company_name": "TCS",
                "email": "anita@tcs.com",
                "phone": "9876543211",
                "source": "cold_call",
                "status": "contacted",
                "priority": "medium",
                "assigned_to": telecaller.id,
                "created_by": telecaller.id,
                "next_follow_up": now + timedelta(days=2),
            },
            {
                "contact_name": "Vikram Patel",
                "company_name": "Wipro",
                "email": "vikram@wipro.com",
                "phone": "9876543212",
                "source": "referral",
                "status": "new",
                "priority": "low",
                "assigned_to": telecaller.id,
                "created_by": telecaller.id,
                "next_follow_up": now + timedelta(days=3),
            },
            {
                "contact_name": "Deepa Nair",
                "company_name": "HCL",
                "email": "deepa@hcl.com",
                "phone": "9876543213",
                "source": "website",
                "status": "converted",
                "priority": "high",
                "assigned_to": telecaller.id,
                "created_by": telecaller.id,
            },
            {
                "contact_name": "Suresh Babu",
                "company_name": "Cognizant",
                "email": "suresh@cognizant.com",
                "phone": "9876543214",
                "source": "campaign",
                "status": "not_interested",
                "priority": "medium",
                "campaign_id": campaign_objs[1].id,
                "assigned_to": telecaller.id,
                "created_by": telecaller.id,
            },
        ]
        lead_objs: list[Lead] = []
        for ld in leads_data:
            existing = (await db.execute(select(Lead).where(Lead.email == ld.get("email")))).scalar_one_or_none()
            if existing is None:
                l = Lead(**ld)
                db.add(l)
                await db.flush()
                lead_objs.append(l)
            else:
                lead_objs.append(existing)
        await db.commit()

        # ------------------------------------------------------------------
        # Deals
        # ------------------------------------------------------------------
        converted_lead = next((l for l in lead_objs if l.status == "converted"), None)
        deals_data = [
            {
                "title": "Infosys Enterprise License",
                "lead_id": lead_objs[0].id,
                "stage": "quotation",
                "value": 250000,
                "payment_status": "pending",
                "payment_due_date": date.today() + timedelta(days=30),
                "owner_id": accounts_user.id,
                "probability": 70,
                "description": "Annual enterprise license deal",
            },
            {
                "title": "TCS Software Bundle",
                "lead_id": lead_objs[1].id,
                "stage": "negotiation",
                "value": 180000,
                "payment_status": "partial",
                "amount_received": 60000,
                "payment_due_date": date.today() + timedelta(days=15),
                "owner_id": accounts_user.id,
                "probability": 85,
            },
            {
                "title": "HCL Full Suite",
                "lead_id": converted_lead.id if converted_lead else None,
                "stage": "payment_received",
                "value": 320000,
                "payment_status": "paid",
                "amount_received": 320000,
                "invoice_number": "INV-2024-001",
                "owner_id": accounts_user.id,
                "probability": 100,
            },
        ]
        for dd in deals_data:
            existing = (await db.execute(select(Deal).where(Deal.title == dd["title"]))).scalar_one_or_none()
            if existing is None:
                d = Deal(**dd)
                db.add(d)
        await db.commit()

        # ------------------------------------------------------------------
        # Tasks
        # ------------------------------------------------------------------
        tasks_data = [
            {
                "title": "Follow up with Rajesh Kumar",
                "category": "follow_up",
                "assigned_to": telecaller.id,
                "assigned_by": admin_user.id,
                "due_date": now + timedelta(days=1),
                "priority": "high",
                "status": "pending",
                "related_lead_id": lead_objs[0].id,
            },
            {
                "title": "Send quotation to TCS",
                "category": "send_quote",
                "assigned_to": accounts_user.id,
                "assigned_by": admin_user.id,
                "due_date": now + timedelta(days=2),
                "priority": "medium",
                "status": "pending",
                "related_lead_id": lead_objs[1].id,
            },
            {
                "title": "Weekly team sync preparation",
                "category": "internal",
                "assigned_to": admin_user.id,
                "assigned_by": user_map["founder@tharamac.com"].id,
                "due_date": now + timedelta(days=7),
                "priority": "low",
                "status": "pending",
            },
        ]
        for td in tasks_data:
            existing = (await db.execute(select(Task).where(Task.title == td["title"]))).scalar_one_or_none()
            if existing is None:
                t = Task(**td)
                db.add(t)
        await db.commit()

        # ------------------------------------------------------------------
        # Default channels
        # ------------------------------------------------------------------
        channels_data = [
            {
                "name": "general",
                "description": "General company-wide channel",
                "type": "general",
                "created_by": user_map["founder@tharamac.com"].id,
                "min_level_to_post": 1,
            },
            {
                "name": "announcements",
                "description": "Company announcements (HR & above)",
                "type": "announcement",
                "created_by": user_map["founder@tharamac.com"].id,
                "min_level_to_post": 2,
            },
        ]
        for cd in channels_data:
            existing = (await db.execute(select(Channel).where(Channel.name == cd["name"]))).scalar_one_or_none()
            if existing is None:
                ch = Channel(**cd)
                db.add(ch)
                await db.flush()
                for u in user_map.values():
                    db.add(ChannelMember(channel_id=ch.id, user_id=u.id))
        await db.commit()

    await engine.dispose()
    print("Seed complete: 6 roles, 6 users, 2 campaigns, 5 leads, 3 deals, 3 tasks, 2 channels created.")


if __name__ == "__main__":
    asyncio.run(seed())
