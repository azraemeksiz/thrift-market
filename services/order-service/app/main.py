"""Order Service: purchases and order history."""
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime

import httpx
from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import INTERNAL_API_KEY, CurrentUser, get_current_user
from .db import get_db, init_db
from .models import Order

LISTING_SERVICE_URL = os.environ.get("LISTING_SERVICE_URL", "http://listing-service:8000")
MESSAGE_SERVICE_URL = os.environ.get("MESSAGE_SERVICE_URL", "http://message-service:8000")
INTERNAL_HEADERS = {"X-Internal-Key": INTERNAL_API_KEY}

log = logging.getLogger("order-service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Order Service", lifespan=lifespan)


class OrderCreate(BaseModel):
    listing_id: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    listing_id: int
    buyer_id: int
    buyer_name: str
    seller_id: int
    seller_name: str
    listing_title: str
    listing_size: str
    listing_image_url: str | None
    price: float
    created_at: datetime


def listing_service_down() -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Listing Service is not available")


async def get_listing(client: httpx.AsyncClient, listing_id: int) -> dict:
    try:
        resp = await client.get(f"{LISTING_SERVICE_URL}/listings/{listing_id}")
    except httpx.HTTPError:
        raise listing_service_down()
    if resp.status_code == 404:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    if resp.status_code != 200:
        raise listing_service_down()
    return resp.json()


async def mark_listing_sold(client: httpx.AsyncClient, listing_id: int) -> None:
    try:
        resp = await client.post(
            f"{LISTING_SERVICE_URL}/internal/listings/{listing_id}/sell", headers=INTERNAL_HEADERS
        )
    except httpx.HTTPError:
        raise listing_service_down()
    if resp.status_code == 409:
        raise HTTPException(status.HTTP_409_CONFLICT, "Listing is already sold")
    if resp.status_code != 200:
        raise listing_service_down()


async def release_listing(client: httpx.AsyncClient, listing_id: int) -> None:
    try:
        await client.post(
            f"{LISTING_SERVICE_URL}/internal/listings/{listing_id}/release", headers=INTERNAL_HEADERS
        )
    except httpx.HTTPError:
        log.error("Could not release listing %s", listing_id)


async def notify_seller(client: httpx.AsyncClient, order: Order) -> None:
    # if the Message Service is down the purchase still works
    try:
        await client.post(
            f"{MESSAGE_SERVICE_URL}/internal/notifications",
            headers=INTERNAL_HEADERS,
            json={
                "user_id": order.seller_id,
                "event": "listing_sold",
                "data": {
                    "order_id": order.id,
                    "listing_id": order.listing_id,
                    "listing_title": order.listing_title,
                    "buyer_name": order.buyer_name,
                    "price": float(order.price),
                },
            },
            timeout=2,
        )
    except httpx.HTTPError:
        log.warning("Could not notify seller %s", order.seller_id)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(
    body: OrderCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    async with httpx.AsyncClient(timeout=5) as client:
        # 1. get the listing
        listing = await get_listing(client, body.listing_id)
        if listing["seller_id"] == user.id:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot buy your own listing")
        if listing["status"] != "active":
            raise HTTPException(status.HTTP_409_CONFLICT, "Listing is already sold")

        # 2. mark it sold (only one buyer can win)
        await mark_listing_sold(client, body.listing_id)

        # 3. save the order, undo step 2 if it fails
        order = Order(
            listing_id=listing["id"],
            buyer_id=user.id,
            buyer_name=user.username,
            seller_id=listing["seller_id"],
            seller_name=listing["seller_name"],
            listing_title=listing["title"],
            listing_size=listing["size"],
            listing_image_url=listing["image_url"],
            price=listing["price"],
        )
        try:
            db.add(order)
            db.commit()
            db.refresh(order)
        except Exception:
            db.rollback()
            await release_listing(client, body.listing_id)
            raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Order could not be saved")

        # 4. notify the seller
        await notify_seller(client, order)

    return order


@app.get("/orders/me", response_model=list[OrderOut])
def my_purchases(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(Order).where(Order.buyer_id == user.id).order_by(Order.created_at.desc())
    ).all()


@app.get("/orders/sales", response_model=list[OrderOut])
def my_sales(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(Order).where(Order.seller_id == user.id).order_by(Order.created_at.desc())
    ).all()
