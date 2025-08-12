# app/api/endpoints/stream_video.py

from fastapi import APIRouter, Query, Depends, Response
from fastapi.responses import StreamingResponse
import cv2
import uuid
import base64
import time
from datetime import datetime
from app.models.model_manager import ModelManager
from app.camera.stream_manager import StreamManager
from app.logs.logger import StreamLogger

router = APIRouter()

model_manager = ModelManager()
stream_logger = StreamLogger()

# Store detection events per session
detection_events = {}


def generate_stream(session_id: str, source_type: str, source_id: str, model_names: list):

    import threading
    import queue


    stream_logger.log(session_id, f"Real-time stream started with models: {model_names}")
    stream = StreamManager(source_type, source_id)
    cap = stream.open()

    models = []
    if model_names:
        for model_name in model_names:
            model = model_manager.load_model(model_name)
            models.append((model_name, model))
            stream_logger.log(session_id, f"Loaded model: {model_name}")

    detection_events[session_id] = None


    frame_idx = 0
    head_count = 0
    detection_message = None
    last_boxes = []
    last_labels = []

    import time
    video_fps = None
    frame_interval = None
    last_frame_time = None

    if source_type == "camera":
        # Real-time camera: use frame queue and thread, skip frames for smoothness
        frame_queue = queue.Queue(maxsize=2)
        stop_flag = threading.Event()

        def frame_reader():
            while not stop_flag.is_set():
                ret, frame = cap.read()
                if not ret:
                    break
                # Always keep only the latest frame
                if frame_queue.full():
                    try:
                        frame_queue.get_nowait()
                    except queue.Empty:
                        pass
                frame_queue.put(frame)
            stop_flag.set()

        reader_thread = threading.Thread(target=frame_reader, daemon=True)
        reader_thread.start()

        while not stop_flag.is_set():
            try:
                frame = frame_queue.get(timeout=1)
            except queue.Empty:
                break

            annotated_frame = cv2.resize(frame, (640, 480))

            if models:
                # Detection logic (same as before)
                detected_labels = []
                new_boxes = []
                for model_name, model in models:
                    results = model(annotated_frame)
                    for box in results[0].boxes:
                        conf = float(box.conf[0].item()) if hasattr(box, "conf") else 1.0
                        if conf < 0.5:
                            continue
                        b = box.xyxy[0].cpu().numpy().astype(int)
                        cls = int(box.cls[0].item()) if box.cls is not None else -1
                        label = model.model.names[cls] if 0 <= cls < len(model.model.names) else "object"
                        detected_labels.append(label)
                        new_boxes.append((b, label))
                        cv2.rectangle(annotated_frame, (b[0], b[1]), (b[2], b[3]), (0, 255, 0), 2)
                        cv2.putText(annotated_frame, label, (b[0], b[1] - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                        label_lc = label.lower()
                        if detection_events[session_id] is None:
                            if model_name == "head.pt" and label_lc == "head datasets - v2 headdatasets v2":
                                head_count += 1
                                detection_message = "Head detected"
                            elif model_name == "smoke.pt" and label_lc == "smoke":
                                detection_message = "Smoke detected"
                            elif model_name == "ppe.pt":
                                if label_lc == "no-vest":
                                    detection_message = "No vest detected"
                                elif label_lc == "no-helmet":
                                    detection_message = "No helmet detected"
                last_boxes = new_boxes
                last_labels = detected_labels

                if detected_labels and frame_idx % 10 == 0:
                    stream_logger.log(session_id, f"Detected labels: {detected_labels}")
                    if any(mn == "head.pt" for mn, _ in models):
                        summary = f"{head_count} head{'s' if head_count != 1 else ''} detected"
                        stream_logger.log(session_id, summary)

                if detection_message and detection_events[session_id] is None:
                    ret2, buffer2 = cv2.imencode('.jpg', annotated_frame)
                    if ret2:
                        img_base64 = base64.b64encode(buffer2.tobytes()).decode('utf-8')
                        timestamp = datetime.now().isoformat()
                        detection_events[session_id] = {
                            "image": img_base64,
                            "timestamp": timestamp,
                            "message": detection_message
                        }

            ret, buffer = cv2.imencode('.jpg', annotated_frame)
            if not ret:
                continue
            frame_bytes = buffer.tobytes()
            yield (b"--frame\r\n"
                   b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")
            frame_idx += 1

        stop_flag.set()
        cap.release()
        stream_logger.log(session_id, "Real-time stream ended.")

    elif source_type == "video":
        # Video: process every frame in order, no skipping
        video_fps = cap.get(cv2.CAP_PROP_FPS)
        if not video_fps or video_fps < 1:
            video_fps = 25  # fallback default
        frame_interval = 1.0 / video_fps
        last_frame_time = None

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            if last_frame_time is None:
                last_frame_time = time.time()

            annotated_frame = cv2.resize(frame, (640, 480))

            if models:
                detected_labels = []
                new_boxes = []
                for model_name, model in models:
                    results = model(annotated_frame)
                    for box in results[0].boxes:
                        conf = float(box.conf[0].item()) if hasattr(box, "conf") else 1.0
                        if conf < 0.5:
                            continue
                        b = box.xyxy[0].cpu().numpy().astype(int)
                        cls = int(box.cls[0].item()) if box.cls is not None else -1
                        label = model.model.names[cls] if 0 <= cls < len(model.model.names) else "object"
                        detected_labels.append(label)
                        new_boxes.append((b, label))
                        cv2.rectangle(annotated_frame, (b[0], b[1]), (b[2], b[3]), (0, 255, 0), 2)
                        cv2.putText(annotated_frame, label, (b[0], b[1] - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                        label_lc = label.lower()
                        if detection_events[session_id] is None:
                            if model_name == "head.pt" and label_lc == "head datasets - v2 headdatasets v2":
                                head_count += 1
                                detection_message = "Head detected"
                            elif model_name == "smoke.pt" and label_lc == "smoke":
                                detection_message = "Smoke detected"
                            elif model_name == "ppe.pt":
                                if label_lc == "no-vest":
                                    detection_message = "No vest detected"
                                elif label_lc == "no-helmet":
                                    detection_message = "No helmet detected"
                last_boxes = new_boxes
                last_labels = detected_labels

                if detected_labels and frame_idx % 10 == 0:
                    stream_logger.log(session_id, f"Detected labels: {detected_labels}")
                    if any(mn == "head.pt" for mn, _ in models):
                        summary = f"{head_count} head{'s' if head_count != 1 else ''} detected"
                        stream_logger.log(session_id, summary)

                if detection_message and detection_events[session_id] is None:
                    ret2, buffer2 = cv2.imencode('.jpg', annotated_frame)
                    if ret2:
                        img_base64 = base64.b64encode(buffer2.tobytes()).decode('utf-8')
                        timestamp = datetime.now().isoformat()
                        detection_events[session_id] = {
                            "image": img_base64,
                            "timestamp": timestamp,
                            "message": detection_message
                        }

            ret2, buffer2 = cv2.imencode('.jpg', annotated_frame)
            if not ret2:
                continue
            frame_bytes = buffer2.tobytes()
            yield (b"--frame\r\n"
                   b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")
            frame_idx += 1

            # Maintain original FPS
            now = time.time()
            elapsed = now - last_frame_time
            sleep_time = frame_interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
            last_frame_time += frame_interval

        cap.release()
        stream_logger.log(session_id, "Real-time stream ended.")



@router.get("/stream")
def stream_video(
    response: Response,
    source_type: str = Query("video", enum=["video", "camera"]),
    source_id: str = Query("sample.mp4"),
    model_names: list[str] = Query(None)
):
    # If model_names is None, treat as empty list (no models)
    if model_names is None:
        model_names = []
    session_id = str(uuid.uuid4())
    response.headers["X-Session-Id"] = session_id
    print(f"[API] /stream started. Session ID: {session_id}")
    return StreamingResponse(
        generate_stream(session_id, source_type, source_id, model_names),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )

# New API: Get detection events (snapshots, timestamps, messages) for a session
@router.get("/detection-events/{session_id}")
def get_detection_events(session_id: str):
    event = detection_events.get(session_id)
    if event:
        return {"detection": event}
    else:
        return {"detection": None}
