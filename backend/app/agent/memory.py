from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.audit.logger import write_audit
from app.auth.dependencies import CurrentUser
from app.database import Base, get_db
from app.security.permissions import RiskLevel
from app.security.sanitizer import SECRET_KEY_PATTERN, mask_text
from app.utils.errors import NotFoundError, PolicyViolation
from app.utils.ids import new_id
from app.utils.time import utcnow


class MemoryEntry(Base):
    __tablename__ = "memory_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MemoryCreate(BaseModel):
    kind: str = Field(pattern=r"^(user_preference|project_history|recent_activity|safe_note)$")
    content: str = Field(min_length=1, max_length=2000)


router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("")
def list_memory(user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> list[dict[str, object]]:
    entries = db.scalars(select(MemoryEntry).where(MemoryEntry.user_id == user.id).order_by(MemoryEntry.created_at.desc())).all()
    return [{"id": e.id, "kind": e.kind, "content": e.content, "created_at": e.created_at} for e in entries]


@router.post("")
def create_memory(payload: MemoryCreate, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, object]:
    if SECRET_KEY_PATTERN.search(payload.content) or mask_text(payload.content) != payload.content:
        raise PolicyViolation("Potential secrets cannot be stored in memory")
    entry = MemoryEntry(user_id=user.id, kind=payload.kind, content=mask_text(payload.content))
    db.add(entry)
    db.commit()
    db.refresh(entry)
    write_audit(db, action_type="memory.created", summary="Safe memory entry created", status="success", risk_level=RiskLevel.LOW_RISK, user_id=user.id, params={"kind": payload.kind})
    return {"id": entry.id, "kind": entry.kind, "content": entry.content, "created_at": entry.created_at}


@router.delete("/{memory_id}")
def delete_memory(memory_id: str, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, bool]:
    entry = db.get(MemoryEntry, memory_id)
    if entry is None or entry.user_id != user.id:
        raise NotFoundError("Memory entry not found")
    db.delete(entry)
    db.commit()
    write_audit(db, action_type="memory.deleted", summary="Memory entry deleted by its owner", status="success", risk_level=RiskLevel.LOW_RISK, user_id=user.id, params={"memory_id": memory_id})
    return {"deleted": True}
