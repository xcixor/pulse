from contextlib import asynccontextmanager
from fastapi import FastAPI
from .api.v1 import router as api_v1_router
from .config import get_settings
from .database import init_db
from .logging_config import configure_logging

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore
    # Startup
    configure_logging()
    init_db()  # TEMP: will be replaced by Alembic migrations
    yield
    # Shutdown (add cleanup if needed)

app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)

@app.get('/')
async def root():
    return {"message": "Welcome to Period Pulse API", "environment": settings.environment}

app.include_router(api_v1_router, prefix='/api/v1')
