from fastapi import FastAPI
from .api.v1 import router as api_v1_router
from .config import get_settings
from .database import init_db

settings = get_settings()

app = FastAPI(title=settings.app_name, debug=settings.debug)

# Initialize DB schema (temporary until migrations introduced)
@app.on_event("startup")
def startup_event():
    init_db()

@app.get('/')
async def root():
    return {"message": "Welcome to Period Pulse API", "environment": settings.environment}

app.include_router(api_v1_router, prefix='/api/v1')
