def compute_score(detections):
    if not detections:
        return 0

    max_score = 0

    class_weights = {
        "Skipped stitch": 25,
        "Broken stitch": 40,
        "Pinched fabric": 35,
        "Crooked seam": 30,
        "Thread sagging": 25,
        "Stain and damage": 35,
        "Overlapped stitch": 20,
    }

    for det in detections:
        confidence = det.get("confidence", 0)
        area_ratio = det.get("mask_area_ratio", 0)
        defect_class = det.get("class", "")

        base = class_weights.get(defect_class, 20)

        score = (
            base
            + confidence * 30
            + area_ratio * 500
        )

        score = int(min(100, max(0, score)))
        max_score = max(max_score, score)
        if detections and max_score < 35:
            max_score = 35

    return max_score