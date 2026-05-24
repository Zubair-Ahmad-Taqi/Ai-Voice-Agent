import json
import uuid
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from livekit.api import AccessToken, VideoGrants, RoomAgentDispatch, RoomConfiguration

from backend.config import get_settings
from backend.schemas import CallRequest, CallResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info(f"LiveKit URL: {settings.livekit_url}")
    logger.info("Voice AI Agent — Appointment Reminder System")
    logger.info("Run the agent worker separately: python agent.py dev")
    yield


app = FastAPI(
    title="Voice AI Agent - Appointment Reminder",
    description="Outbound calling agent using LiveKit + OpenAI Realtime",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


# ─── API Routes ───────────────────────────────────────────────────────────────


@app.post("/api/start-call", response_model=CallResponse)
async def start_call(request: CallRequest):
    """
    Start a voice call session:
    1. Creates a unique room name
    2. Generates an access token for the browser participant
    3. The token includes agent dispatch — LiveKit auto-dispatches the agent to the room
    """
    settings = get_settings()

    # Build call context to pass to the agent via metadata
    call_context = {
        "patient_name": request.patient_name,
        "appointment_date": request.appointment_date,
        "appointment_time": request.appointment_time,
        "doctor_name": request.doctor_name,
        "phone_number": request.phone_number,
    }
    metadata_json = json.dumps(call_context)

    # Generate unique room name
    room_name = f"call-{uuid.uuid4().hex[:8]}"

    # Create access token for the browser participant
    # The RoomConfiguration with agent dispatch ensures the agent joins automatically
    token = (
        AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
        .with_identity(f"user-{uuid.uuid4().hex[:6]}")
        .with_name(request.patient_name)
        .with_grants(VideoGrants(room_join=True, room=room_name))
        .with_room_config(
            RoomConfiguration(
                agents=[
                    RoomAgentDispatch(
                        agent_name="appointment-agent",
                        metadata=metadata_json,
                    )
                ],
            ),
        )
        .to_jwt()
    )

    logger.info(f"Call started: room={room_name}, patient={request.patient_name}")

    return CallResponse(
        status="ready",
        room_name=room_name,
        token=token,
        livekit_url=settings.livekit_url,
    )


# ─── Frontend ─────────────────────────────────────────────────────────────────


@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    """Serve the frontend HTML page."""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return HTMLResponse(content=index_path.read_text())
    return HTMLResponse(content="<h1>Frontend not found</h1>", status_code=404)
