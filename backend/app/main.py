import os

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import logger, db
from .scheduler import start
from .api import router
from .config import STATIC_DIR, PORT


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.setup()
    db.init_db()
    start()
    logger.info(f"Tipi Store Updater basladildi (port {PORT})")
    yield


app = FastAPI(title="Tipi Store Updater", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

# Faza 2: frontend burada servis edilir (frontend qovlugu movcud olanda)
if os.path.isdir(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
