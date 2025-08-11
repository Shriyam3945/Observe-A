# app/main.py

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from app.schemas.request_models import StreamRequest
from app.schemas.response_models import StatusResponse, ModelListResponse, CameraListResponse
from app.detection.detector import run_detection, stream_logger
from app.utils.config import AVAILABLE_MODELS, CAMERA_SOURCES
from app.api.endpoints import stream_video
import os
from fastapi.middleware.cors import CORSMiddleware

import re



# In-memory mapping for assigned models per camera
assigned_camera_models = {}

app = FastAPI(title="YOLO Video Detection API")

# Allow all origins and expose X-Session-Id header
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Session-Id"],
)


@app.get("/get-session-id")
def get_session_id():
    import uuid
    session_id = str(uuid.uuid4())
    return {"session_id": session_id}


# Endpoint to fetch the latest session ID from the log file
@app.get("/latest-session-id")
def get_latest_session_id():
    log_path = os.path.join(os.path.dirname(__file__), '..', 'stream.log')
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        # Search from the end for the latest session start
        for line in reversed(lines):
            match = re.search(r"\[Session: ([a-f0-9\-]+)\] Real-time stream started", line)
            if match:
                return {"session_id": match.group(1)}
        raise HTTPException(status_code=404, detail="No session found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

app.include_router(stream_video.router)

@app.get("/health", response_model=StatusResponse)
def health_check():
    return {"message": "Service is up and running."}


@app.get("/models", response_model=ModelListResponse)
def get_models():
    return {"available_models": AVAILABLE_MODELS}


@app.get("/cameras", response_model=CameraListResponse)
def get_cameras():
    return {"available_sources": list(CAMERA_SOURCES.keys())}


@app.post("/start-stream", response_model=StatusResponse)
def start_stream(req: StreamRequest):
    try:
        session_id = run_detection(req.source_type, req.source_id, req.models)
        # If this is a camera, store assigned models
        if req.source_type == "camera":
            assigned_camera_models[req.source_id] = req.models
        return {"message": f"Detection started. Session ID: {session_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# API to get assigned models for a camera
@app.get("/assigned-models/{camera_id}")
def get_assigned_models(camera_id: str):
    models = assigned_camera_models.get(camera_id)
    if models is None:
        raise HTTPException(status_code=404, detail="No models assigned to this camera.")
    return {"camera_id": camera_id, "assigned_models": models}


@app.get("/logs/{session_id}", response_model=StatusResponse)
def get_logs(session_id: str):
    logs = stream_logger.get_logs(session_id)
    if not logs:
        raise HTTPException(status_code=404, detail="No logs found for this session.")
    return {"message": "\n".join(logs)}


@app.get("/download/{session_id}")
def download_video(session_id: str):
    video_path = f"outputs/{session_id}.mp4"
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video not found.")
    return FileResponse(video_path, media_type="video/mp4", filename=f"{session_id}.mp4")
