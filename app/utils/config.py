# app/utils/config.py

CAMERA_SOURCES = {
    "camera_1": "rtsp://admin:Admin@123@192.168.0.178:554/cam/realmonitor?channel=1&subtype=0",
    "camera_2": "rtsp://admin:Admin@123@192.168.0.179:554/cam/realmonitor?channel=1&subtype=0"
}

VIDEO_DIR = "./videos"

MODEL_DIR = "./models"
AVAILABLE_MODELS = ["smoke.pt", "ppe.pt", "head.pt"]
