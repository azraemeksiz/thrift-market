"""Message Service: live chat over WebSocket + real-time notifications.

The events are listed in docs/03-communication.md
"""
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .auth import CurrentUser, decode_token, get_current_user, require_internal_key
from .connections import manager
from .db import SessionLocal, get_db, init_db
from .models import Message

USER_SERVICE_URL = os.environ.get("USER_SERVICE_URL", "http://user-service:8000")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Message Service", lifespan=lifespan)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sender_id: int
    sender_name: str
    receiver_id: int
    receiver_name: str
    listing_id: int | None
    content: str
    created_at: datetime


class IncomingMessage(BaseModel):
    type: str = "message"
    to: int
    content: str = Field(min_length=1, max_length=2000)
    listing_id: int | None = None


class ConversationOut(BaseModel):
    partner_id: int
    partner_name: str
    online: bool
    last_message: MessageOut


class NotificationIn(BaseModel):
    user_id: int
    event: str
    data: dict = {}


_username_cache: dict[int, str] = {}


async def lookup_username(user_id: int) -> str | None:
    if user_id in _username_cache:
        return _username_cache[user_id]
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            resp = await client.get(f"{USER_SERVICE_URL}/users/{user_id}")
    except httpx.HTTPError:
        return None
    if resp.status_code != 200:
        return None
    _username_cache[user_id] = resp.json()["username"]
    return _username_cache[user_id]


def save_message(sender: CurrentUser, receiver_name: str, incoming: IncomingMessage) -> MessageOut:
    with SessionLocal() as db:
        msg = Message(
            sender_id=sender.id,
            sender_name=sender.username,
            receiver_id=incoming.to,
            receiver_name=receiver_name,
            listing_id=incoming.listing_id,
            content=incoming.content.strip(),
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return MessageOut.model_validate(msg)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(default="")):
    # browsers can't set headers on a websocket, so the token is in the url
    try:
        user = decode_token(token)
    except HTTPException:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(user.id, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                incoming = IncomingMessage.model_validate(json.loads(raw))
            except (json.JSONDecodeError, ValidationError):
                await websocket.send_json({"type": "error", "detail": "Invalid message"})
                continue
            if incoming.to == user.id:
                await websocket.send_json({"type": "error", "detail": "You cannot message yourself"})
                continue

            receiver_name = await lookup_username(incoming.to)
            if receiver_name is None:
                await websocket.send_json({"type": "error", "detail": "Receiver not found"})
                continue

            # db call is blocking -> run it in a thread
            saved = await run_in_threadpool(save_message, user, receiver_name, incoming)
            event = {"type": "message", "message": saved.model_dump(mode="json")}
            await manager.send_to_user(incoming.to, event)  # live to the receiver
            await manager.send_to_user(user.id, event)      # and to all tabs of the sender
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(user.id, websocket)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/messages/conversations", response_model=list[ConversationOut])
def conversations(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    messages = db.scalars(
        select(Message)
        .where(or_(Message.sender_id == user.id, Message.receiver_id == user.id))
        .order_by(Message.created_at.desc(), Message.id.desc())
    ).all()
    result: dict[int, ConversationOut] = {}
    for m in messages:
        partner_id = m.receiver_id if m.sender_id == user.id else m.sender_id
        if partner_id in result:
            continue
        partner_name = m.receiver_name if m.sender_id == user.id else m.sender_name
        result[partner_id] = ConversationOut(
            partner_id=partner_id,
            partner_name=partner_name,
            online=manager.is_online(partner_id),
            last_message=MessageOut.model_validate(m),
        )
    return list(result.values())


@app.get("/messages/with/{partner_id}", response_model=list[MessageOut])
def history(partner_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(Message)
        .where(
            or_(
                (Message.sender_id == user.id) & (Message.receiver_id == partner_id),
                (Message.sender_id == partner_id) & (Message.receiver_id == user.id),
            )
        )
        .order_by(Message.created_at, Message.id)
    ).all()


@app.get("/messages/online/{user_id}")
def online(user_id: int, _: CurrentUser = Depends(get_current_user)):
    return {"user_id": user_id, "online": manager.is_online(user_id)}


@app.post("/internal/notifications", dependencies=[Depends(require_internal_key)])
async def push_notification(body: NotificationIn):
    await manager.send_to_user(
        body.user_id, {"type": "notification", "event": body.event, "data": body.data}
    )
    return {"delivered": manager.is_online(body.user_id)}
