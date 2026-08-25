"""Audit logging (research §4): same-transaction write, append-only."""
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.user import User


def write_audit(
    db: Session,
    *,
    actor: User | None,
    module: str,
    action: str,
    target_type: str,
    target_id: int | str | None = None,
    changes: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor.id if actor else None,
            actor_name=actor.username if actor else "system",
            module=module,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            changes=changes,
        )
    )
