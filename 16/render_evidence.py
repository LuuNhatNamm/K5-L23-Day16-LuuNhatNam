import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "evidence"
CASES = (
    ("proposed", "c936d348-99cf17b9", "01-proposed-verified.png"),
    ("proposed", "be3159f3-16212270", "02-proposed-false-alarm.png"),
    ("baseline", "bb3bb8c0-c140b72f", "03-baseline-score-zero.png"),
)
FULL, TILE, MISSED, MATCHED = "#32e3ff", "#ffa431", "#ff57b6", "#98f569"


def read_by(path, *keys):
    with path.open(encoding="utf-8", newline="") as file:
        return {tuple(row[key] for key in keys): row for row in csv.DictReader(file)}


def draw_panel(canvas, image, region, origin, size, boxes):
    x0, y0, x1, y1 = region
    width, height = size
    canvas.paste(image.crop(region).resize(size, Image.Resampling.LANCZOS), origin)
    draw = ImageDraw.Draw(canvas)
    for (left, top, right, bottom), color in boxes:
        left, top, right, bottom = max(left, x0), max(top, y0), min(right, x1), min(bottom, y1)
        if right <= left or bottom <= top:
            continue
        positions = (
            origin[0] + (left - x0) * width / (x1 - x0),
            origin[1] + (top - y0) * height / (y1 - y0),
            origin[0] + (right - x0) * width / (x1 - x0) - 1,
            origin[1] + (bottom - y0) * height / (y1 - y0) - 1,
        )
        if positions[2] > positions[0] and positions[3] > positions[1]:
            draw.rectangle(positions, outline=color, width=3)


def main():
    predictions = json.loads((ROOT / "predictions/pool.json").read_text(encoding="utf-8"))
    pool = {row["sample_id"]: row for row in predictions["samples"]}
    scores = read_by(ROOT / "predictions/missed_scores.csv", "sample_id")
    checks = read_by(OUTPUT / "verification.csv", "method", "sample_id")
    manifest = read_by(ROOT / "data_manifest.csv", "sample_id")
    font = ImageFont.load_default(size=18)
    title = ImageFont.load_default(size=23)
    for method, sample_id, filename in CASES:
        rights = manifest[sample_id,]
        if rights["rights_status"] != "allowed" or rights["share_allowed"] != "yes":
            raise ValueError(f"Evidence image is not cleared for sharing: {sample_id}")
        row = pool[sample_id]
        score = scores[sample_id,]
        check = checks[method, sample_id]
        small = json.loads(check["small_gt_boxes"])
        best = json.loads(score["best_bbox_xyxy"]) if score["best_bbox_xyxy"] else None
        missed = next((box["bbox_xyxy"] for box in small if box["missed"]), None)
        focus = missed or best
        width, height = row["width"], row["height"]
        cx, cy = (focus[0] + focus[2]) / 2, (focus[1] + focus[3]) / 2
        left = max(0, min(int(cx - 78), width - 156))
        top = max(0, min(int(cy - 63), height - 126))
        crop = (left, top, left + 156, top + 126)
        full = [(box["bbox_xyxy"], FULL) for box in row["pred_full"]]
        ground = [(box["bbox_xyxy"], MISSED if box["missed"] else MATCHED) for box in small]

        with Image.open(ROOT / row["filepath"]) as source:
            image = source.convert("RGB")
        canvas = Image.new("RGB", (1272, 544), "#16202c")
        draw = ImageDraw.Draw(canvas)
        draw.text((16, 12), f"{sample_id}   |   {method} rank {check['rank']}   |   score {float(score['missed_score']):.3f}", font=title)
        draw.text((16, 54), "Original image: full-image detections", font=font)
        draw.text((744, 54), "Zoom: prediction and ground truth", font=font)
        draw_panel(canvas, image, (0, 0, width, height), (16, 84), (704, 396), full + ground)
        draw_panel(canvas, image, crop, (744, 84), (490, 396), full + ([(best, TILE)] if best else []) + ground)
        draw = ImageDraw.Draw(canvas)
        for x, (color, label) in zip((16, 244, 492, 783), (
            (FULL, "Full-image prediction"), (TILE, "Top tile suspect"),
            (MISSED, "Small GT missed"), (MATCHED, "Small GT matched"),
        )):
            draw.text((x, 491), label, font=font, fill=color)
        draw.text((16, 521), "Source: BDD100K Object Detection val. Data license in ../BDD100K-LICENSE.rst.", font=font)
        canvas.save(OUTPUT / filename)


if __name__ == "__main__":
    main()
