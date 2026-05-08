"""Dispatch notifications via Telegram, Slack, and email."""
import httpx
import structlog
from app.core.config import settings

logger = structlog.get_logger()


async def send_telegram_notification(chat_id: str, message: str) -> bool:
    bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    if not bot_token:
        logger.warning("TELEGRAM_BOT_TOKEN not configured")
        return False
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={"chat_id": chat_id, "text": message, "parse_mode": "Markdown"},
            )
            return r.status_code == 200
    except Exception as e:
        logger.error("Telegram notification failed", error=str(e))
        return False


async def send_slack_notification(webhook_url: str, message: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(webhook_url, json={"text": message})
            return r.status_code == 200
    except Exception as e:
        logger.error("Slack notification failed", error=str(e))
        return False


async def dispatch_to_user_channels(user_settings, title: str, body: str) -> None:
    """Send notification via all enabled channels for a user."""
    if user_settings.telegram_enabled and user_settings.telegram_chat_id:
        await send_telegram_notification(user_settings.telegram_chat_id, f"*{title}*\n{body}")
    if user_settings.slack_enabled and user_settings.slack_webhook_url:
        await send_slack_notification(user_settings.slack_webhook_url, f"*{title}*\n{body}")
