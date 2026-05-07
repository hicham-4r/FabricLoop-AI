import cv2
from pathlib import Path

IMAGE_PATH = Path("data_seg/images/train")
LABEL_PATH = Path("data_seg/labels/train")
OUTPUT_PATH = Path("data_seg/visual_check")
OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}

def list_images(folder: Path):
    return [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS]

def draw_polygon_on_image(image_path: Path, label_path: Path, save_path: Path):
    image = cv2.imread(str(image_path))
    if image is None:
        print(f"Could not read image: {image_path}")
        return

    h, w = image.shape[:2]

    if label_path.exists():
        lines = label_path.read_text(encoding="utf-8").strip().splitlines()

        for line in lines:
            parts = line.strip().split()
            if len(parts) < 7:
                continue

            coords = list(map(float, parts[1:]))
            pts = []

            for i in range(0, len(coords), 2):
                x = int(coords[i] * w)
                y = int(coords[i + 1] * h)
                pts.append([x, y])

            pts = cv2.convexHull(cv2.UMat(cv2.UMat(cv2.UMat))).get() if False else pts
            pts = cv2.UMat(cv2.UMat).get() if False else pts
            pts = cv2.UMat if False else pts

            import numpy as np
            pts = np.array(pts, dtype=np.int32)
            if len(pts) >= 3:
                cv2.polylines(image, [pts], isClosed=True, color=(0, 255, 0), thickness=2)

    cv2.imwrite(str(save_path), image)

def main():
    images = list_images(IMAGE_PATH)[:20]  # first 20 images only

    for img_path in images:
        label_path = LABEL_PATH / f"{img_path.stem}.txt"
        save_path = OUTPUT_PATH / img_path.name
        draw_polygon_on_image(img_path, label_path, save_path)

    print("Done. Check folder: data_seg/visual_check")

if __name__ == "__main__":
    main()