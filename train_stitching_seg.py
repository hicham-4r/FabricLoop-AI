from ultralytics import YOLO

def main():
    model = YOLO("yolov8s-seg.pt")  # safer first step on 8 GB VRAM

    model.train(
        data="data_stitching_seg/data.yaml",
        epochs=100,
        patience=25,
        imgsz=768,
        batch=4,
        device=0,
        workers=0,
        cache=True,
        optimizer="AdamW",
        lr0=0.001,
        lrf=0.01,
        cos_lr=True,
        close_mosaic=10,
        degrees=5.0,
        translate=0.05,
        scale=0.20,
        shear=0.0,
        perspective=0.0,
        fliplr=0.5,
        flipud=0.0,
        mosaic=0.5,
        mixup=0.0,
        copy_paste=0.2,
        project="runs/segment/models",
        name="stitchingnet_seg_v2",
        pretrained=True,
        save=True
    )

if __name__ == "__main__":
    main()