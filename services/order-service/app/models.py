from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    # unique: one listing can only be sold once
    listing_id: Mapped[int] = mapped_column(unique=True, index=True)
    buyer_id: Mapped[int] = mapped_column(index=True)
    buyer_name: Mapped[str] = mapped_column(String(30))
    seller_id: Mapped[int] = mapped_column(index=True)
    seller_name: Mapped[str] = mapped_column(String(30))
    # copy of the listing at the time of purchase
    listing_title: Mapped[str] = mapped_column(String(100))
    listing_size: Mapped[str] = mapped_column(String(10))
    listing_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
