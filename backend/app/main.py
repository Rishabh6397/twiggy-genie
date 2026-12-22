from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.routes import router as auth_router
from app.db import models  # noqa: F401  (tables register hone ke liye)
from app.db.database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Twiggy Genie")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)


@app.get("/health")
def health():
    return {"status": "ok"}