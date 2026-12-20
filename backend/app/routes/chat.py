"""Private messaging endpoints for accepted creator collaborations."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ChatMessage, CollaborationRequest, Creator
from app.routes.auth import get_current_creator, require_csrf
from app.schemas import ChatMessageCreate, ChatMessageResponse

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _accepted_request_or_404(request_id: int, creator: Creator, db: Session):
    request = db.get(CollaborationRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if creator.id not in (request.sender_id, request.recipient_id):
        raise HTTPException(status_code=403, detail="You cannot access this conversation.")
    if request.status != "accepted":
        raise HTTPException(status_code=403, detail="Chat is available only after a request is accepted.")
    return request


@router.get("/conversations")
def list_conversations(
    current_creator: Creator = Depends(get_current_creator),
    db: Session = Depends(get_db),
):
    """List only accepted collaborations involving the authenticated creator."""
    requests = db.scalars(
        select(CollaborationRequest).where(
            CollaborationRequest.status == "accepted",
            or_(
                CollaborationRequest.sender_id == current_creator.id,
                CollaborationRequest.recipient_id == current_creator.id,
            ),
        ).order_by(CollaborationRequest.updated_at.desc(), CollaborationRequest.id.desc())
    ).all()

    conversations = []
    for request in requests:
        other_id = request.recipient_id if request.sender_id == current_creator.id else request.sender_id
        other = db.get(Creator, other_id)
        latest = db.scalar(
            select(ChatMessage)
            .where(ChatMessage.collaboration_request_id == request.id)
            .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
            .limit(1)
        )
        conversations.append({
            "request_id": request.id,
            "creator": {"id": other.id, "name": other.name, "username": other.username,
                        "city": other.city, "niche": other.niche},
            "last_message": latest.body if latest else None,
            "last_message_at": latest.created_at if latest else request.updated_at,
        })
    return conversations


@router.get("/conversations/{request_id}/messages", response_model=list[ChatMessageResponse])
def list_messages(
    request_id: int,
    limit: int = Query(default=100, ge=1, le=200),
    current_creator: Creator = Depends(get_current_creator),
    db: Session = Depends(get_db),
):
    _accepted_request_or_404(request_id, current_creator, db)
    rows = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.collaboration_request_id == request_id)
        .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        .limit(limit)
    ).all()
    return list(reversed(rows))


@router.post(
    "/conversations/{request_id}/messages",
    response_model=ChatMessageResponse,
    status_code=201,
)
def create_message(
    request_id: int,
    payload: ChatMessageCreate,
    current_creator: Creator = Depends(get_current_creator),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
):
    request = _accepted_request_or_404(request_id, current_creator, db)
    message = ChatMessage(
        collaboration_request_id=request.id,
        sender_id=current_creator.id,
        body=payload.body,
        created_at=datetime.now(timezone.utc),
    )
    db.add(message)
    request.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(message)
    return message
