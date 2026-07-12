from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from db import Base, engine
from routers import avatars, garments, jobs
from storage import STORAGE_ROOT

app = FastAPI(title="Digital Twin API")

app.include_router(jobs.router)
app.include_router(avatars.router)
app.include_router(garments.router)

STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
app.mount("/files", StaticFiles(directory=STORAGE_ROOT), name="files")


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok"}
