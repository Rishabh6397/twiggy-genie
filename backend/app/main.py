import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth.routes import router as auth_router
from app.commerce.routes import router as commerce_router
from app.commerce.service import CommerceError
from app.config import settings
from app.genie.routes import router as genie_router
from app.db import models  # noqa: F401  (registers tables on Base)
from app.db.database import Base, engine, get_db
from app.db.models import Dish, Restaurant
from app.db.seed import ensure_menu_loaded
from app.mcp_server.server import gateway
from starlette.routing import Route
from sqlalchemy import func, select
from sqlalchemy.orm import Session


log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.auto_seed:
        try:
            if ensure_menu_loaded():
                log.info("Loaded the Twiggy menu (restaurants and dishes) into the database.")
        except Exception:  # never stop the API because seeding failed
            log.exception("Could not load the menu. Run: python -m app.db.seed")
    inner = gateway.start()
    async with inner.router.lifespan_context(inner):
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
app.router.routes.append(Route("/mcp", gateway))  # Twiggy MCP server (Streamable HTTP)
app.router.routes.append(Route("/mcp/", gateway))


@app.exception_handler(CommerceError)
async def commerce_error_handler(request: Request, exc: CommerceError):
    detail = {"code": exc.code, "message": exc.message, **exc.extra}
    return JSONResponse(status_code=exc.status, content={"detail": detail})


@app.get("/health")
def health(db: Session = Depends(get_db)):
    return {
        "status": "ok",
        "restaurants": db.scalar(select(func.count()).select_from(Restaurant)),
        "dishes": db.scalar(select(func.count()).select_from(Dish)),
    }
