import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MIN_CONFIDENCE = 0.30
SMALL_HEIGHT_PX = 40
MATCH_IOU = 0.50


def iou(first, second):
    ax1, ay1, ax2, ay2 = first
    bx1, by1, bx2, by2 = second
    intersection = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(0, min(ay2, by2) - max(ay1, by1))
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - intersection
    return intersection / union if union > 0 else 0.0


def score_image(sample):
    full_boxes = [
        box["bbox_xyxy"] for box in sample["pred_full"] if box["confidence"] >= MIN_CONFIDENCE
    ]
    suspects = []
    for box in sample["pred_tiles"]:
        bounds = box["bbox_xyxy"]
        height = round(bounds[3] - bounds[1], 6)
        if box["confidence"] < MIN_CONFIDENCE or not 0 < height < SMALL_HEIGHT_PX:
            continue
        max_iou = max((iou(bounds, full) for full in full_boxes), default=0.0)
        if max_iou < MATCH_IOU:
            suspects.append((box, height, max_iou))

    result = {
        "sample_id": sample["sample_id"], "filepath": sample["filepath"],
        "missed_score": 0.0, "suspect_count": len(suspects),
        "best_bbox_xyxy": "", "best_height_px": "", "best_max_iou": "", "best_tile_id": "",
    }
    if suspects:
        best, height, max_iou = max(suspects, key=lambda candidate: candidate[0]["confidence"])
        result.update({
            "missed_score": best["confidence"], "best_bbox_xyxy": json.dumps(best["bbox_xyxy"]),
            "best_height_px": height, "best_max_iou": round(max_iou, 9),
            "best_tile_id": best["tile_id"],
        })
    return result


def main():
    with (ROOT / "data_manifest.csv").open(encoding="utf-8", newline="") as file:
        manifest = list(csv.DictReader(file))

    scores = []
    for role in ("dev", "pool"):
        source = ROOT / "predictions" / f"{role}.json"
        predictions = json.loads(source.read_text(encoding="utf-8"))
        samples = predictions["samples"]
        expected = [row["sample_id"] for row in manifest if row["role"] == role]
        if predictions["role"] != role or [sample["sample_id"] for sample in samples] != expected:
            raise ValueError(f"Prediction IDs do not match manifest for {role}")
        if predictions["confidence"] > MIN_CONFIDENCE:
            raise ValueError(f"{source} discarded predictions required by the confidence threshold")

        rows = [{"role": role, **score_image(sample)} for sample in samples]
        rows.sort(key=lambda row: (-row["missed_score"], row["sample_id"]))
        scores.extend(rows)
        flagged = sum(row["suspect_count"] > 0 for row in rows)
        print(f"{role}: {flagged}/{len(rows)} flagged images, {sum(row['suspect_count'] for row in rows)} suspect boxes")

    destination = ROOT / "predictions" / "missed_scores.csv"
    temporary = destination.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(scores[0]))
        writer.writeheader()
        writer.writerows(scores)
    temporary.replace(destination)
    print(f"Saved {len(scores)} image scores to {destination}")


if __name__ == "__main__":
    main()
