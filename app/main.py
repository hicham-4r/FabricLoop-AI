from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import Response
from pathlib import Path
import shutil
import threading
import numpy as np
import cv2

from app.detector import detect, model
from app.scorer import compute_score
from app.decision import get_decision
from app.llm import generate_recommendation
from app.database import init_db, save_inspection

app = FastAPI()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

init_db()

LATEST_LIVE_FRAME = None
LATEST_LIVE_RESULT = {"source": "mobile_live", "detections": []}
LIVE_LOCK = threading.Lock()


def draw_red_boxes(frame, detections):
    annotated = frame.copy()

    for det in detections:
        bbox = det.get("bbox", [])
        if len(bbox) != 4:
            continue

        x1, y1, x2, y2 = map(int, bbox)
        cls_name = str(det.get("class", "defect"))
        conf = float(det.get("confidence", 0))

        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 0, 255), 3)

        label = f"{cls_name} {conf:.2f}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)

        y_text = max(30, y1)
        cv2.rectangle(
            annotated,
            (x1, y_text - th - 12),
            (x1 + tw + 12, y_text),
            (0, 0, 255),
            -1,
        )
        cv2.putText(
            annotated,
            label,
            (x1 + 6, y_text - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

    return annotated


def encode_jpg(frame):
    ok, buffer = cv2.imencode(".jpg", frame)
    if not ok:
        return None
    return buffer.tobytes()


def build_live_detections(frame):
    results = model.predict(frame, conf=0.25, verbose=False)
    detections = []

    for result in results:
        boxes = result.boxes
        if boxes is None:
            continue

        for box in boxes:
            cls_id = int(box.cls[0].item())
            confidence = float(box.conf[0].item())
            x1, y1, x2, y2 = box.xyxy[0].tolist()

            detections.append({
                "class": model.names[cls_id],
                "confidence": round(confidence, 2),
                "bbox": [int(x1), int(y1), int(x2), int(y2)],
            })

    return detections


@app.get("/")
def root():
    return {"message": "FabricLoop backend works"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/latest_live_result")
def latest_live_result():
    with LIVE_LOCK:
        return LATEST_LIVE_RESULT


@app.get("/latest_live_frame")
def latest_live_frame():
    with LIVE_LOCK:
        frame_bytes = LATEST_LIVE_FRAME

    if not frame_bytes:
        return Response(status_code=204)

    return Response(content=frame_bytes, media_type="image/jpeg")


@app.post("/live_detect")
async def live_detect(file: UploadFile = File(...)):
    global LATEST_LIVE_FRAME, LATEST_LIVE_RESULT

    contents = await file.read()

    np_arr = np.frombuffer(contents, np.uint8)
    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    if frame is None:
        return {"detections": []}

    detections = build_live_detections(frame)
    annotated = draw_red_boxes(frame, detections)
    frame_bytes = encode_jpg(annotated)

    with LIVE_LOCK:
        LATEST_LIVE_FRAME = frame_bytes
        LATEST_LIVE_RESULT = {
            "source": "mobile_live",
            "detections": detections
        }

    return {"detections": detections}


@app.post("/inspect")
def inspect_image(
    file: UploadFile = File(...),
    source: str = Form("unknown")
):
    global LATEST_LIVE_FRAME, LATEST_LIVE_RESULT

    file_path = UPLOAD_DIR / file.filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    detections = detect(str(file_path))
    score = compute_score(detections)
    decision = get_decision(score)

    defect_type = detections[0]["class"] if detections else "aucun_defaut"

    try:
        recommendation = generate_recommendation(defect_type, score, decision)
    except Exception as e:
        recommendation = f"Erreur Ollama: {str(e)}"

    original = cv2.imread(str(file_path))
    annotated_path = UPLOAD_DIR / f"annotated_{file.filename}"

    if original is not None:
        annotated = draw_red_boxes(original, detections)
        cv2.imwrite(str(annotated_path), annotated)
        annotated_bytes = encode_jpg(annotated)

        with LIVE_LOCK:
            LATEST_LIVE_FRAME = annotated_bytes
            LATEST_LIVE_RESULT = {
                "source": f"{source}_capture",
                "detections": detections
            }
    else:
        annotated_path = None

    result = {
        "filename": file.filename,
        "saved_path": str(file_path),
        "annotated_path": str(annotated_path) if annotated_path else "",
        "detections": detections,
        "score": score,
        "decision": decision,
        "recommendation": recommendation
    }

    try:
        save_inspection(result, source=source)
    except Exception as e:
        print(f"Database save error: {e}")

    return result