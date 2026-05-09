from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import structlog, os

from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1 import (
    auth, users, leads, call_logs, campaigns, deals, tasks,
    messages, escalations, notifications, dashboard, reports,
)
from app.api.v1 import (
    imports, bulk, quotations, goals, leaderboard,
    profile, settings as settings_router, calendar, onboarding,
    audit, exports, email_composer,
)
from app.api.v1 import (
    email_templates, announcements, sms, whatsapp, video_calls,
    analytics, workflows, leaves, attendance_api, performance_reviews,
    webhooks_api, recurring_deals, proposals, payment_logs,
)
from app.api.v1 import (
    chatbot, smart_assign, sentiment, deal_prediction,
    products, documents, task_comments, shared_notes, deal_approvals,
    qr_codes, two_factor, notification_settings, booking, esignature,
    surveys, dashboard_builder, comparison_reports, email_tracking,
    google_calendar, team_availability,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables ensured", app=settings.APP_NAME)
    yield
    await engine.dispose()
    logger.info("Database connections closed")


app = FastAPI(title=settings.APP_NAME, version="4.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded files as static files (avatars, documents)
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(os.path.join(UPLOAD_DIR, "avatars"), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "documents"), exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"detail": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"}},
    )


PREFIX = "/api/v1"

# Existing routers
app.include_router(auth.router, prefix=PREFIX)
app.include_router(users.router, prefix=PREFIX)
app.include_router(users.roles_router, prefix=PREFIX)
app.include_router(leads.router, prefix=PREFIX)
app.include_router(call_logs.router, prefix=PREFIX)
app.include_router(campaigns.router, prefix=PREFIX)
app.include_router(deals.router, prefix=PREFIX)
app.include_router(tasks.router, prefix=PREFIX)
app.include_router(messages.router, prefix=PREFIX)
app.include_router(messages.channels_router, prefix=PREFIX)
app.include_router(escalations.router, prefix=PREFIX)
app.include_router(notifications.router, prefix=PREFIX)
app.include_router(dashboard.router, prefix=PREFIX)
app.include_router(reports.router, prefix=PREFIX)

# New feature routers
app.include_router(imports.router, prefix=PREFIX)
app.include_router(bulk.router, prefix=PREFIX)
app.include_router(quotations.router, prefix=PREFIX)
app.include_router(goals.router, prefix=PREFIX)
app.include_router(leaderboard.router, prefix=PREFIX)
app.include_router(profile.router, prefix=PREFIX)
app.include_router(settings_router.router, prefix=PREFIX)
app.include_router(calendar.router, prefix=PREFIX)
app.include_router(onboarding.router, prefix=PREFIX)
app.include_router(audit.router, prefix=PREFIX)
app.include_router(exports.router, prefix=PREFIX)
app.include_router(email_composer.router, prefix=PREFIX)

# v3 feature routers
app.include_router(email_templates.router, prefix=PREFIX)
app.include_router(announcements.router, prefix=PREFIX)
app.include_router(sms.router, prefix=PREFIX)
app.include_router(whatsapp.router, prefix=PREFIX)
app.include_router(video_calls.router, prefix=PREFIX)
app.include_router(analytics.router, prefix=PREFIX)
app.include_router(workflows.router, prefix=PREFIX)
app.include_router(leaves.router, prefix=PREFIX)
app.include_router(attendance_api.router, prefix=PREFIX)
app.include_router(performance_reviews.router, prefix=PREFIX)
app.include_router(webhooks_api.router, prefix=PREFIX)
app.include_router(recurring_deals.router, prefix=PREFIX)
app.include_router(proposals.router, prefix=PREFIX)
app.include_router(payment_logs.router, prefix=PREFIX)

# v4 feature routers
app.include_router(chatbot.router, prefix=PREFIX)
app.include_router(smart_assign.router, prefix=PREFIX)
app.include_router(sentiment.router, prefix=PREFIX)
app.include_router(deal_prediction.router, prefix=PREFIX)
app.include_router(products.router, prefix=PREFIX)
app.include_router(documents.router, prefix=PREFIX)
app.include_router(task_comments.router, prefix=PREFIX)
app.include_router(shared_notes.router, prefix=PREFIX)
app.include_router(deal_approvals.router, prefix=PREFIX)
app.include_router(qr_codes.router, prefix=PREFIX)
app.include_router(two_factor.router, prefix=PREFIX)
app.include_router(notification_settings.router, prefix=PREFIX)
app.include_router(booking.router, prefix=PREFIX)
app.include_router(esignature.router, prefix=PREFIX)
app.include_router(surveys.router, prefix=PREFIX)
app.include_router(dashboard_builder.router, prefix=PREFIX)
app.include_router(comparison_reports.router, prefix=PREFIX)
app.include_router(email_tracking.router, prefix=PREFIX)
app.include_router(google_calendar.router, prefix=PREFIX)
app.include_router(team_availability.router, prefix=PREFIX)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "app": settings.APP_NAME, "version": "4.0.0"}
