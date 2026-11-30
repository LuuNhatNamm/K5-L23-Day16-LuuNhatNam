import argparse
import csv
import json
import math
from dataclasses import asdict, is_dataclass
from pathlib import Path

import torch
import torchvision
import transformers
from PIL import Image
from torchvision.ops import nms
from transformers import AutoImageProcessor, AutoModelForObjectDetection


ROOT = Path(__file__).resolve().parent
MODEL_ID = "PekingU/rtdetr_r18vd"
REVISION = "ac77a11ff0170a41b771c03264987f8ce2b0d753"
CONFIDENCE = 0.30
TILE_OVERLAP = 0.20
TILE_NMS_IOU = 0.50


def tile_windows(width, height):
    tile_width = math.ceil(width / (2 - TILE_OVERLAP))
    tile_height = math.ceil(height / (2 - TILE_OVERLAP))
    return [
        (left, top, left + tile_width, top + tile_height)
        for top in (0, height - tile_height)
        for left in (0, width - tile_width)
    ]


def person_predictions(result, person_id, window, tile_id=None):
    left, top, right, bottom = window
    width, height = right - left, bottom - top
    for label, score, box in zip(
        result["labels"].tolist(), result["scores"].tolist(), result["boxes"].tolist(), strict=True
    ):
        if label != person_id:
            continue
        x1, y1, x2, y2 = box
        bounds = [
            round(left + max(0, x1), 6), round(top + max(0, y1), 6),
            round(left + min(width, x2), 6), round(top + min(height, y2), 6),
        ]
        if bounds[2] > bounds[0] and bounds[3] > bounds[1]:
            prediction = {"bbox_xyxy": bounds, "confidence": round(score, 6)}
            if tile_id is not None:
                prediction["tile_id"] = tile_id
            yield prediction


def infer_image(image_path, processor, model, person_id, batch_size, *, use_tiles=True):
    with Image.open(image_path) as source:
        image = source.convert("RGB")

    tiles = tile_windows(*image.size) if use_tiles else []
    windows = [(0, 0, image.width, image.height), *tiles]
    image_views = [image, *(image.crop(window) for window in tiles)]
    results = []
    for start in range(0, len(image_views), batch_size):
        batch = image_views[start : start + batch_size]
        inputs = processor(images=batch, return_tensors="pt").to(model.device)
        output = model(**inputs)
        results.extend(processor.post_process_object_detection(
            output,
            threshold=CONFIDENCE,
            target_sizes=[(view.height, view.width) for view in batch],
        ))

    full = list(person_predictions(results[0], person_id, windows[0]))
    tiled = [
        box
        for tile_id, (window, result) in enumerate(zip(tiles, results[1:], strict=True))
        for box in person_predictions(result, person_id, window, tile_id)
    ]
    if tiled:
        retained = nms(
            torch.tensor([box["bbox_xyxy"] for box in tiled], dtype=torch.float32),
            torch.tensor([box["confidence"] for box in tiled], dtype=torch.float32),
            TILE_NMS_IOU,
        ).tolist()
        tiled = [tiled[index] for index in retained]
    return image.width, image.height, tiles, full, tiled


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=("dev", "pool"))
    parser.add_argument("--batch-size", type=int, default=5, choices=range(1, 6))
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    args = parser.parse_args()

    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading {MODEL_ID} on {device}", flush=True)

    cached_model = ROOT / ".runtime/rtdetr-r18"
    if (cached_model / "model.safetensors").is_file():
        model_source = str(cached_model)
        load_options = {"local_files_only": True}
    else:
        model_source = MODEL_ID
        load_options = {"revision": REVISION}
    processor = AutoImageProcessor.from_pretrained(model_source, **load_options)
    model = AutoModelForObjectDetection.from_pretrained(model_source, **load_options).to(device).eval()
    person_id = next(index for index, name in model.config.id2label.items() if name == "person")
    processor_size = asdict(processor.size) if is_dataclass(processor.size) else dict(processor.size)
    settings = {
        "model": MODEL_ID, "revision": REVISION, "role": args.role,
        "confidence": CONFIDENCE, "tile_overlap": TILE_OVERLAP,
        "tile_nms_iou": TILE_NMS_IOU, "device": device,
        "batch_size": args.batch_size, "processor": type(processor).__name__,
        "processor_size": processor_size,
        "torch": str(torch.__version__), "torchvision": torchvision.__version__,
        "transformers": transformers.__version__,
    }
    json.dumps(settings)

    with (ROOT / "data_manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["role"] == args.role]
    samples = []
    with torch.inference_mode():
        for index, row in enumerate(rows, start=1):
            path = ROOT / args.role / "images" / row["source_item_id"]
            width, height, tiles, full, tiled = infer_image(path, processor, model, person_id, args.batch_size)
            samples.append({
                "sample_id": row["sample_id"], "filepath": path.relative_to(ROOT).as_posix(),
                "width": width, "height": height, "tiles_xyxy": tiles,
                "pred_full": full, "pred_tiles": tiled,
            })
            if index == 1 or index % 25 == 0 or index == len(rows):
                print(f"{args.role}: {index}/{len(rows)} images", flush=True)

    destination = ROOT / "predictions" / f"{args.role}.json"
    destination.parent.mkdir(exist_ok=True)
    temp = destination.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as file:
        json.dump({**settings, "samples": samples}, file, indent=2)
        file.write("\n")
    temp.replace(destination)
    print(f"Saved 2 prediction fields for {len(samples)} images to {destination}", flush=True)


if __name__ == "__main__":
    main()
