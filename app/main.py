from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket
from .api.v1 import router as api_v1_router
from .config import get_settings
from .database import init_db  # TODO: remove after confirming Alembic workflow in all environments
from .logging_config import configure_logging
from .websocket import websocket_endpoint

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore
    configure_logging()
    # NOTE: Rely on Alembic migrations; fallback only if tables absent (dev convenience)
    try:
        init_db()
    except Exception:  # pragma: no cover - safety net
        pass
    yield

app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)

@app.get('/')
async def root():
    return {"message": "Welcome to Period Pulse API", "environment": settings.environment}

app.include_router(api_v1_router, prefix='/api/v1')

# WebSocket endpoint for real-time alerts
@app.websocket('/ws/alerts')
async def alerts_websocket(websocket: WebSocket):
    await websocket_endpoint(websocket)

