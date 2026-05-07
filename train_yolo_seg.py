from ultralytics import YOLO

def main():
    model = YOLO("yolov8s-seg.pt")

    model.train(
        data="data_seg/data.yaml",
        epochs=50,
        imgsz=1024,
        batch=4,
        device=0,
        workers=0,
        project="runs/segment/models",
        name="fabricloop_seg_v3"
    )

if __name__ == "__main__":
    main()