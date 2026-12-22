"""Listing Service: clothing listings (size, price, condition, status)."""
import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from .auth import CurrentUser, get_current_user, require_internal_key
from .db import get_db, init_db
from .models import Listing

USER_SERVICE_URL = os.environ.get("USER_SERVICE_URL", "http://user-service:8000")

Category = Literal["tops", "bottoms", "dresses", "outerwear", "shoes", "accessories"]
Size = Literal["XS", "S", "M", "L", "XL", "XXL", "One size"]
Condition = Literal["new", "like_new", "good", "fair"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Listing Service", lifespan=lifespan)


class ListingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(default="", max_length=2000)
    category: Category
    size: Size
    condition: Condition
    price: float = Field(gt=0, le=100000)
    image_url: str | None = Field(default=None, max_length=500)


class ListingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    category: Category | None = None
    size: Size | None = None
    condition: Condition | None = None
    price: float | None = Field(default=None, gt=0, le=100000)
    image_url: str | None = Field(default=None, max_length=500)


class ListingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    seller_id: int
    seller_name: str
    title: str
    description: str
    category: str
    size: str
    condition: str
    price: float
    image_url: str | None
    status: str
    created_at: datetime


def get_listing_or_404(db: Session, listing_id: int) -> Listing:
    listing = db.get(Listing, listing_id)
    if listing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    return listing


def get_own_active_listing(db: Session, listing_id: int, user: CurrentUser) -> Listing:
    listing = get_listing_or_404(db, listing_id)
    if listing.seller_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only change your own listings")
    if listing.status != "active":
        raise HTTPException(status.HTTP_409_CONFLICT, "A sold listing cannot be changed")
    return listing


async def fetch_seller_name(user: CurrentUser) -> str:
    # if the User Service is down, use the name from the token
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            resp = await client.get(f"{USER_SERVICE_URL}/users/{user.id}")
        if resp.status_code == 200:
            return resp.json()["username"]
    except httpx.HTTPError:
        pass
    return user.username


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/listings", response_model=list[ListingOut])
def list_listings(
    db: Session = Depends(get_db),
    status_: Literal["active", "sold", "all"] = Query("active", alias="status"),
    q: str | None = None,
    category: Category | None = None,
    size: Size | None = None,
    seller_id: int | None = None,
):
    stmt = select(Listing).order_by(Listing.created_at.desc())
    if status_ != "all":
        stmt = stmt.where(Listing.status == status_)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(or_(Listing.title.ilike(pattern), Listing.description.ilike(pattern)))
    if category:
        stmt = stmt.where(Listing.category == category)
    if size:
        stmt = stmt.where(Listing.size == size)
    if seller_id is not None:
        stmt = stmt.where(Listing.seller_id == seller_id)
    return db.scalars(stmt).all()


@app.get("/listings/{listing_id}", response_model=ListingOut)
def get_listing(listing_id: int, db: Session = Depends(get_db)):
    return get_listing_or_404(db, listing_id)


@app.post("/listings", response_model=ListingOut, status_code=status.HTTP_201_CREATED)
async def create_listing(
    body: ListingCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    seller_name = await fetch_seller_name(user)
    listing = Listing(seller_id=user.id, seller_name=seller_name, **body.model_dump())
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


@app.patch("/listings/{listing_id}", response_model=ListingOut)
def update_listing(
    listing_id: int,
    body: ListingUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = get_own_active_listing(db, listing_id, user)
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is None and field != "image_url":
            continue  # these columns can't be empty
        setattr(listing, field, value)
    db.commit()
    db.refresh(listing)
    return listing


@app.delete("/listings/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_listing(
    listing_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = get_own_active_listing(db, listing_id, user)
    db.delete(listing)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/internal/listings/{listing_id}/sell",
    response_model=ListingOut,
    dependencies=[Depends(require_internal_key)],
)
def mark_sold(listing_id: int, db: Session = Depends(get_db)):
    # one UPDATE with status = 'active' in the WHERE, so if two buyers
    # come at the same time only one of them changes the row
    result = db.execute(
        update(Listing)
        .where(Listing.id == listing_id, Listing.status == "active")
        .values(status="sold")
    )
    db.commit()
    listing = get_listing_or_404(db, listing_id)
    if result.rowcount == 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "Listing is already sold")
    db.refresh(listing)
    return listing


@app.post(
    "/internal/listings/{listing_id}/release",
    response_model=ListingOut,
    dependencies=[Depends(require_internal_key)],
)
def release(listing_id: int, db: Session = Depends(get_db)):
    # undo the sale if the order could not be saved
    db.execute(
        update(Listing)
        .where(Listing.id == listing_id, Listing.status == "sold")
        .values(status="active")
    )
    db.commit()
    listing = get_listing_or_404(db, listing_id)
    db.refresh(listing)
    return listing
