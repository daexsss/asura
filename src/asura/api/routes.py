"""FastAPI routes for ASURA HTTP API"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

from asura.conversation.service import ConversationService
from asura.storage.database import init_database
from asura.storage.repository import EventRepository

# Initialize FastAPI app
app = FastAPI(
    title="ASURA API",
    description="AI Driving Companion with Personality and Environment Intelligence",
    version="0.1.0",
)

# Global service instance (initialized on startup)
service: Optional[ConversationService] = None
event_repo: Optional[EventRepository] = None


@app.on_event("startup")
async def startup_event():
    """Initialize service on startup"""
    global service, event_repo
    await init_database()
    service = ConversationService()
    event_repo = EventRepository()
    print("ASURA service initialized")


# Request/Response models
class ChatRequest(BaseModel):
    session_id: str
    text: str


class ChatResponse(BaseModel):
    response: str
    intent: Optional[str] = None
    scope: Optional[str] = None
    data_sources_used: List[str] = []
    used_environment: bool = False
    guard_warnings: List[str] = []


class EnvironmentResponse(BaseModel):
    snapshot_id: str
    timestamp: str
    location: Dict[str, float]
    weather: Optional[Dict[str, Any]] = None
    astronomy: Optional[Dict[str, Any]] = None


class EventResponse(BaseModel):
    event_id: str
    event_type: str
    text: Optional[str] = None
    explanation: Optional[str] = None
    facts_used: List[str] = []


# Routes
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "ASURA",
        "version": "0.1.0",
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Handle user message

    Args:
        request: Chat request with session_id and text

    Returns:
        ASURA's response
    """
    if service is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        result = await service.handle_user_message(
            session_id=request.session_id,
            text=request.text,
        )

        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


@app.post("/v1/environment/refresh")
async def refresh_environment():
    """
    Refresh environment data

    Returns:
        Updated environment snapshot
    """
    if service is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        snapshot = await service.refresh_environment()
        return snapshot
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error refreshing environment: {str(e)}")


@app.get("/v1/environment/current")
async def get_current_environment():
    """
    Get current environment state

    Returns:
        Current environment snapshot
    """
    if service is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        snapshot = await service.get_current_environment()
        return snapshot
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting environment: {str(e)}")


@app.post("/v1/events/ingest")
async def ingest_events():
    """
    Process environment update and detect events

    Returns:
        List of detected events and responses
    """
    if service is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        events = await service.process_environment_update()
        return {
            "events_detected": len(events),
            "events": events,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error ingesting events: {str(e)}")


@app.get("/v1/events/history")
async def get_event_history(limit: int = 10):
    """
    Get recent event history

    Args:
        limit: Maximum number of events to return

    Returns:
        List of recent events
    """
    if event_repo is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        events = await event_repo.get_recent_events(limit=limit)
        return {
            "count": len(events),
            "events": events,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting event history: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
