"""User Service: registration, login and issuing JWT tokens."""
from contextlib import asynccontextmanager

import bcrypt
from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import CurrentUser, create_token, get_current_user
from .db import get_db, init_db
from .models import User


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="User Service", lifespan=lifespan)


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_.]+$")
    password: str = Field(min_length=6, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/users/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: Credentials, db: Session = Depends(get_db)):
    password_hash = bcrypt.hashpw(body.password.encode(), bcrypt.gensalt()).decode()
    user = User(username=body.username, password_hash=password_hash)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # unique constraint on username
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Username is already taken")
    return TokenOut(access_token=create_token(user.id, user.username), user=UserOut.model_validate(user))


@app.post("/users/login", response_model=TokenOut)
def login(body: Credentials, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == body.username))
    if user is None or not bcrypt.checkpw(body.password.encode(), user.password_hash.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong username or password")
    return TokenOut(access_token=create_token(user.id, user.username), user=UserOut.model_validate(user))


@app.get("/users/me", response_model=UserOut)
def me(current: CurrentUser = Depends(get_current_user)):
    return UserOut(id=current.id, username=current.username)


@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    # used by the Listing and Message services
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user
