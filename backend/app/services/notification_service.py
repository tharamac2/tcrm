from sqlalchemy.ext.asyncio import AsyncSession
from app.models.notification import Notification
from app.models.activity_log import ActivityLog


async def create_notification(
    db: AsyncSession,
    user_id: str,
    title: str,
    body: str,
    notification_type: str,
    link_entity_type: str | None = None,
    link_entity_id: str | None = None,
) -> None:
    notification = Notification(
        user_id=user_id,
        title=title,
        body=body,
        type=notification_type,
        link_entity_type=link_entity_type,
        link_entity_id=link_entity_id,
    )
    db.add(notification)


async def write_activity(
    db: AsyncSession,
    user_id: str,
    action: str,
    entity_type: str,
    entity_id: str,
    metadata: dict,
    ip_address: str | None = None,
) -> None:
    log = ActivityLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_=metadata,
        ip_address=ip_address,
    )
    db.add(log)
