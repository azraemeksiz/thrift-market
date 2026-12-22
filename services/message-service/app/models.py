from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    sender_id: Mapped[int] = mapped_column(index=True)
    sender_name: Mapped[str] = mapped_column(String(30))
    receiver_id: Mapped[int] = mapped_column(index=True)
    receiver_name: Mapped[str] = mapped_column(String(30))
    # optional, which listing the message is about
    listing_id: Mapped[int | None] = mapped_column(nullable=True)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
