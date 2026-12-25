from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.db.database import get_db
from app.db.models import User
from app.genie.engine import respond

router = APIRouter(prefix="/api/genie")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)


@router.post("/chat")
def chat(body: ChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return respond(db, user, body.message)
