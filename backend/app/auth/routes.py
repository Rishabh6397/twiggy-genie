import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.auth.schemas import EvalProfile, LoginIn, ProfileFields, SignupIn
from app.auth.security import create_token, hash_password, verify_password
from app.db.database import get_db
from app.db.models import User

router = APIRouter()


def user_out(u: User) -> dict:
    return {
        "id": u.id,
        "email": u.email,
        "name": u.name,
        "city": u.city,
        "address": u.address,
        "diet": u.diet,
        "allergens": u.allergens,
        "budget": u.budget,
    }


@router.post("/api/auth/signup")
def signup(body: SignupIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == body.email)):
        raise HTTPException(409, "Email already registered")
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        **body.model_dump(exclude={"email", "password"}),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two signups with the same email at the same moment
        db.rollback()
        raise HTTPException(409, "Email already registered")
    db.refresh(user)
    return {"token": create_token(user.id), "user": user_out(user)}


@router.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"token": create_token(user.id), "user": user_out(user)}


@router.get("/api/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user)


@router.put("/api/me/profile")
def update_profile(
    body: ProfileFields,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Only fields the client actually sent are changed, so a partial update
    # can never silently wipe the user's allergens.
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return user_out(user)


@router.post("/api/eval/token")
def eval_token(body: EvalProfile, db: Session = Depends(get_db)):
    """Fresh user with the given profile; token works as MCP bearer token."""
    user = User(
        email=f"eval-{uuid.uuid4().hex}@eval.twiggy.local",
        password_hash=hash_password(secrets.token_urlsafe(24)),
        **body.model_dump(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user.id)}
