# app/schemas/response_models.py

from pydantic import BaseModel
from typing import List

class StatusResponse(BaseModel):
    message: str

class ModelListResponse(BaseModel):
    available_models: List[str]

class CameraListResponse(BaseModel):
    available_sources: List[str]
