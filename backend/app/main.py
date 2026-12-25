from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth.routes import router as auth_router
from app.commerce.routes import router as commerce_router
from app.commerce.service import CommerceError
from app.config import settings
from app.genie.routes import router as genie_router
from app.db import models  # noqa: F401  (registers tables on Base)
from app.db.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Twiggy Genie", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(commerce_router)
app.include_router(genie_router)


@app.exception_handler(CommerceError)
async def commerce_error_handler(request: Request, exc: CommerceError):
    detail = {"code": exc.code, "message": exc.message, **exc.extra}
    return JSONResponse(status_code=exc.status, content={"detail": detail})


@app.get("/health")
def health():
    return {"status": "ok"}
