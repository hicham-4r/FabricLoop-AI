import json
import shutil
from pathlib import Path

# =========================
# PATHS
# =========================
ROOT = Path("external_datasets/StitchingNet-Seg")
COCO_DIR = ROOT / "coco_annotations"
DATASET_DIR = ROOT / "dataset"

OUT_ROOT = Path("data_stitching_seg")
OUT_IMG_TRAIN = OUT_ROOT / "images" / "train"
OUT_IMG_VAL = OUT_ROOT / "images" / "val"
OUT_LBL_TRAIN = OUT_ROOT / "labels" / "train"
OUT_LBL_VAL = OUT_ROOT / "labels" / "val"

TRAIN_JSON = COCO_DIR / "coco_train.json"
VAL_JSON = COCO_DIR / "coco_val.json"


def ensure_dirs():
    for folder in [OUT_IMG_TRAIN, OUT_IMG_VAL, OUT_LBL_TRAIN, OUT_LBL_VAL]:
        folder.mkdir(parents=True, exist_ok=True)


def clear_output():
    for folder in [OUT_IMG_TRAIN, OUT_IMG_VAL, OUT_LBL_TRAIN, OUT_LBL_VAL]:
        if folder.exists():
            for p in folder.iterdir():
                if p.is_file():
                    p.unlink()


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_category_map(coco):
    categories = sorted(coco["categories"], key=lambda x: x["id"])
    cat_id_to_yolo = {cat["id"]: i for i, cat in enumerate(categories)}
    yolo_names = [cat["name"] for cat in categories]
    return cat_id_to_yolo, yolo_names


def index_annotations(coco):
    ann_map = {}
    for ann in coco["annotations"]:
        image_id = ann["image_id"]
        ann_map.setdefault(image_id, []).append(ann)
    return ann_map


def find_image_path(file_name: str):
    direct_path = DATASET_DIR / file_name
    if direct_path.exists():
        return direct_path

    base = Path(file_name).name
    matches = list(DATASET_DIR.rglob(base))
    if matches:
        return matches[0]

    return None


def normalize_polygon(segmentation, w, h):
    coords = []
    for i in range(0, len(segmentation), 2):
        x = segmentation[i] / w
        y = segmentation[i + 1] / h
        coords.extend([f"{x:.6f}", f"{y:.6f}"])
    return coords


def choose_polygon(seg):
    if isinstance(seg, dict):
        return None

    if not isinstance(seg, list) or len(seg) == 0:
        return None

    polygons = [poly for poly in seg if isinstance(poly, list) and len(poly) >= 6]
    if not polygons:
        return None

    polygons.sort(key=len, reverse=True)
    return polygons[0]


def convert_split(coco_path: Path, out_img_dir: Path, out_lbl_dir: Path, cat_id_to_yolo):
    coco = load_json(coco_path)
    ann_map = index_annotations(coco)

    copied = 0
    labeled = 0
    skipped_missing = 0
    skipped_no_polygon = 0

    for img in coco["images"]:
        image_id = img["id"]
        file_name = img["file_name"]
        w = img["width"]
        h = img["height"]

        src_img = find_image_path(file_name)
        if src_img is None:
            print(f"Image not found: {file_name}")
            skipped_missing += 1
            continue

        dst_img = out_img_dir / Path(file_name).name
        shutil.copy2(src_img, dst_img)
        copied += 1

        label_lines = []
        anns = ann_map.get(image_id, [])

        for ann in anns:
            polygon = choose_polygon(ann.get("segmentation", None))
            if polygon is None:
                skipped_no_polygon += 1
                continue

            coords = normalize_polygon(polygon, w, h)
            if len(coords) < 6:
                continue

            cls_id = cat_id_to_yolo[ann["category_id"]]
            line = f"{cls_id} " + " ".join(coords)
            label_lines.append(line)

        if label_lines:
            label_path = out_lbl_dir / f"{Path(file_name).stem}.txt"
            label_path.write_text("\n".join(label_lines), encoding="utf-8")
            labeled += 1

    print(f"\nSplit: {coco_path.name}")
    print(f"Copied images: {copied}")
    print(f"Labeled images: {labeled}")
    print(f"Skipped missing images: {skipped_missing}")
    print(f"Skipped non-polygon annotations: {skipped_no_polygon}")


def write_data_yaml(out_root: Path, names):
    yaml_path = out_root / "data.yaml"
    lines = [
        "path: data_stitching_seg",
        "train: images/train",
        "val: images/val",
        "",
        "names:"
    ]
    for i, name in enumerate(names):
        lines.append(f"  {i}: {name}")

    yaml_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {yaml_path}")


def main():
    ensure_dirs()
    clear_output()

    train_coco = load_json(TRAIN_JSON)
    cat_id_to_yolo, names = build_category_map(train_coco)

    print("YOLO class mapping:")
    for cat_id, yolo_id in cat_id_to_yolo.items():
        print(f"COCO category {cat_id} -> YOLO class {yolo_id}")

    convert_split(TRAIN_JSON, OUT_IMG_TRAIN, OUT_LBL_TRAIN, cat_id_to_yolo)
    convert_split(VAL_JSON, OUT_IMG_VAL, OUT_LBL_VAL, cat_id_to_yolo)
    write_data_yaml(OUT_ROOT, names)

    print("\nDone. Dataset ready in data_stitching_seg/")


if __name__ == "__main__":
    main()