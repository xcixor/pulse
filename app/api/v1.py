from fastapi import APIRouter

router = APIRouter()

@router.get('/health', tags=["system"])
async def health_check():
    return {"status": "ok"}

@router.get('/sentiment_data', tags=["sentiment"], summary="Get all analyzed sentiment data (placeholder)")
async def sentiment_data():
    # TODO: integrate with database layer
    return {"data": [], "message": "Placeholder endpoint"}

@router.get('/sentiment_by_location/{location}', tags=["sentiment"], summary="Get sentiment breakdown for a location (placeholder)")
async def sentiment_by_location(location: str):
    return {"location": location, "positive": 0, "negative": 0, "neutral": 0}

@router.get('/trends', tags=["analysis"], summary="Get trending topics (placeholder)")
async def trends():
    return {"trends": []}

@router.get('/alarms', tags=["alerts"], summary="Get current alarms (placeholder)")
async def alarms():
    return {"alarms": []}

@router.get('/reports', tags=["reports"], summary="Get available reports (placeholder)")
async def reports():
    return {"reports": []}
