# app/detector/live_detector.py

import cv2
import uuid
import os
from app.models.model_manager import ModelManager
from app.camera.stream_manager import StreamManager
from app.logs.logger import StreamLogger

model_manager = ModelManager()
stream_logger = StreamLogger()

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def run_detection(source_type: str, source_id: str, model_names: list):
    session_id = str(uuid.uuid4())
    stream_logger.log(session_id, f"Live stream started with models: {model_names}")

    stream = StreamManager(source_type, source_id)
    cap = stream.open()

    models = []
    for model_name in model_names:
        model = model_manager.load_model(model_name)
        models.append((model_name, model))
        stream_logger.log(session_id, f"Loaded model: {model_name}")

    # Prepare output writer for saving
    output_video_path = os.path.join(OUTPUT_DIR, f"{session_id}.mp4")
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    writer = cv2.VideoWriter(output_video_path, cv2.VideoWriter_fourcc(*'mp4v'), fps, (width, height))

    try:
        for frame in stream.read_frames():
            if frame is None:
                break

            annotated_frame = frame.copy()

            for model_name, model in models:
                results = model(annotated_frame)
                detected = []
                for box in results[0].boxes:
                    b = box.xyxy[0].cpu().numpy().astype(int)
                    cls = int(box.cls[0].item()) if box.cls is not None else -1
                    label = model.model.names[cls] if 0 <= cls < len(model.model.names) else "object"
                    detected.append(f"{label} at {b.tolist()}")
                    cv2.rectangle(annotated_frame, (b[0], b[1]), (b[2], b[3]), (0, 255, 0), 2)
                    cv2.putText(annotated_frame, label, (b[0], b[1] - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                # Log detailed info for this frame
                stream_logger.log(
                    session_id,
                    f"{model_name}: {len(results[0].boxes)} objects detected: {', '.join(detected)}"
                )

            # Save the frame
            writer.write(annotated_frame)

            # Encode frame to JPEG and yield it for MJPEG streaming
            ret, jpeg = cv2.imencode('.jpg', annotated_frame)
            if not ret:
                continue

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')

    finally:
        stream.release()
        writer.release()
        stream_logger.log(session_id, f"Live stream ended. Saved to: {output_video_path}")
