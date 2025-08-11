# app/schemas/request_models.py

from pydantic import BaseModel
from typing import List, Optional

class StreamRequest(BaseModel):
    source_type: str  # "camera" or "video"
    source_id: str    # camera_1 / camera_2 / filename.mp4
    models: List[str] # smoke.pt, ppe.pt, head.pt
