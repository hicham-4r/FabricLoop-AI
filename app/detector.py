from ultralytics import YOLO
import numpy as np

model = YOLO("runs/segment/runs/segment/models/stitchingnet_seg_better/weights/best.pt")
print("Loaded model:", model.ckpt_path if hasattr(model, "ckpt_path") else "unknown")
print("Classes:", model.names)
def detect(image_path: str):
    results = model.predict(image_path, conf=0.2)

    detections = []

    for result in results:
        boxes = result.boxes
        masks = result.masks

        if boxes is None:
            continue

        for i, box in enumerate(boxes):
            cls_id = int(box.cls[0].item())
            confidence = float(box.conf[0].item())
            x1, y1, x2, y2 = box.xyxy[0].tolist()

            segmentation = []
            mask_area_ratio = 0.0

            if masks is not None and i < len(masks.xy):
                polygon = masks.xy[i]
                segmentation = [[int(x), int(y)] for x, y in polygon]

                if len(polygon) >= 3:
                    poly = np.array(polygon, dtype=np.float32)
                    area = 0.5 * abs(
                        np.dot(poly[:, 0], np.roll(poly[:, 1], 1)) -
                        np.dot(poly[:, 1], np.roll(poly[:, 0], 1))
                    )
                    img_h, img_w = result.orig_shape
                    mask_area_ratio = float(area / (img_w * img_h))

            detections.append({
                "class": model.names[cls_id],
                "confidence": round(confidence, 2),
                "bbox": [int(x1), int(y1), int(x2), int(y2)],
                "segmentation": segmentation,
                "mask_area_ratio": round(mask_area_ratio, 4)
            })

    return detections