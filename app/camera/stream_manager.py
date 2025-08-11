# app/camera/stream_manager.py

import cv2
from app.utils.config import CAMERA_SOURCES, VIDEO_DIR
import os

class StreamManager:
    def __init__(self, source_type: str, source_id: str):
        self.capture = None
        self.source_type = source_type
        self.source_id = source_id

    def open(self):
        if self.source_type == "camera":
            # Accept direct URLs (for IP Webcam or similar)
            if self.source_id.startswith("http"):
                source = self.source_id
            else:
                source = CAMERA_SOURCES.get(self.source_id)
                if not source:
                    raise ValueError(f"Camera source '{self.source_id}' not found.")
        elif self.source_type == "video":
            source = os.path.join(VIDEO_DIR, self.source_id)
            if not os.path.exists(source):
                raise FileNotFoundError(f"Video file '{self.source_id}' not found.")
        else:
            raise ValueError("Invalid source type. Choose 'camera' or 'video'.")

        self.capture = cv2.VideoCapture(source)

        if not self.capture.isOpened():
            raise RuntimeError(f"Failed to open stream: {source}")

        return self.capture

    def read_frames(self):
        while self.capture.isOpened():
            ret, frame = self.capture.read()
            if not ret:
                break
            yield frame

    def release(self):
        if self.capture:
            self.capture.release()
