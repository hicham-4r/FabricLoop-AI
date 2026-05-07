from pathlib import Path
import random
import shutil
import cv2

# =========================
# PATHS
# =========================
RAW_DEFECT = Path("raw/defect_images")
RAW_NODEFECT = Path("raw/nodefect_images")
RAW_MASK = Path("raw/mask_images")

OUT_IMAGES_TRAIN = Path("data/images/train")
OUT_IMAGES_VAL = Path("data/images/val")
OUT_LABELS_TRAIN = Path("data/labels/train")
OUT_LABELS_VAL = Path("data/labels/val")

# =========================
# SETTINGS
# =========================
VAL_RATIO = 0.2
RANDOM_SEED = 42
CLASS_ID = 0
MIN_CONTOUR_AREA = 10

random.seed(RANDOM_SEED)

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}

def list_images(folder: Path):
    if not folder.exists():
        print(f"Folder not found: {folder}")
        return []
    return [p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in IMG_EXTS]

def split_items(items, val_ratio=0.2):
    random.shuffle(items)
    n_val = int(len(items) * val_ratio)
    val_items = items[:n_val]
    train_items = items[n_val:]
    return train_items, val_items


def build_mask_index(mask_folder: Path):
    index = {}
    for p in list_images(mask_folder):
        stem = p.stem

        # remove "_mask" from names like 0018_010_03_mask
        if stem.endswith("_mask"):
            stem = stem[:-5]

        index[stem] = p
    return index

def mask_to_yolo_labels(mask_path: Path, image_width: int, image_height: int):
    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return []

    _, thresh = cv2.threshold(mask, 1, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    labels = []

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < MIN_CONTOUR_AREA:
            continue

        x, y, w, h = cv2.boundingRect(cnt)

        x_center = (x + w / 2) / image_width
        y_center = (y + h / 2) / image_height
        width = w / image_width
        height = h / image_height

        label_line = f"{CLASS_ID} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}"
        labels.append(label_line)

    return labels


def write_label_file(label_path: Path, lines):
    label_path.write_text("\n".join(lines), encoding="utf-8")


def clear_output_folders():
    for folder in [OUT_IMAGES_TRAIN, OUT_IMAGES_VAL, OUT_LABELS_TRAIN, OUT_LABELS_VAL]:
        folder.mkdir(parents=True, exist_ok=True)

        for item in folder.iterdir():
            if item.is_file():
                item.unlink()


def process_defect_images(images, out_img_dir: Path, out_lbl_dir: Path, mask_index):
    missing_masks = 0
    processed = 0

    for img_path in images:
        mask_path = mask_index.get(img_path.stem)

        if mask_path is None:
            print(f"Missing mask for: {img_path.name}")
            missing_masks += 1
            continue

        image = cv2.imread(str(img_path))
        if image is None:
            print(f"Could not read image: {img_path}")
            continue

        h, w = image.shape[:2]
        labels = mask_to_yolo_labels(mask_path, w, h)

        shutil.copy2(img_path, out_img_dir / img_path.name)
        label_path = out_lbl_dir / f"{img_path.stem}.txt"
        write_label_file(label_path, labels)

        processed += 1

    return processed, missing_masks


def process_nodefect_images(images, out_img_dir: Path):
    processed = 0

    for img_path in images:
        shutil.copy2(img_path, out_img_dir / img_path.name)
        processed += 1

    return processed


def main():
    clear_output_folders()

    defect_images = list_images(RAW_DEFECT)
    nodefect_images = list_images(RAW_NODEFECT)
    mask_index = build_mask_index(RAW_MASK)

    print(f"Defect images found: {len(defect_images)}")
    print(f"No-defect images found: {len(nodefect_images)}")
    print(f"Masks found: {len(mask_index)}")

    if len(defect_images) == 0:
        print("No defect images found. Check raw/defect_images")
        return

    if len(mask_index) == 0:
        print("No mask images found. Check raw/mask_images")
        return

    train_defect, val_defect = split_items(defect_images, VAL_RATIO)
    train_nodefect, val_nodefect = split_items(nodefect_images, VAL_RATIO)

    processed_train_defect, missing_train = process_defect_images(
        train_defect, OUT_IMAGES_TRAIN, OUT_LABELS_TRAIN, mask_index
    )

    processed_val_defect, missing_val = process_defect_images(
        val_defect, OUT_IMAGES_VAL, OUT_LABELS_VAL, mask_index
    )

    processed_train_nodefect = process_nodefect_images(train_nodefect, OUT_IMAGES_TRAIN)
    processed_val_nodefect = process_nodefect_images(val_nodefect, OUT_IMAGES_VAL)

    print("\nDataset preparation finished.")
    print(f"Processed defect train images: {processed_train_defect}")
    print(f"Processed defect val images: {processed_val_defect}")
    print(f"Processed no-defect train images: {processed_train_nodefect}")
    print(f"Processed no-defect val images: {processed_val_nodefect}")
    print(f"Missing train masks: {missing_train}")
    print(f"Missing val masks: {missing_val}")


if __name__ == "__main__":
    main()