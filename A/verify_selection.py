import argparse
import csv
import hashlib
import json
import random
from pathlib import Path

from score_missed_people import MATCH_IOU, MIN_CONFIDENCE, SMALL_HEIGHT_PX, iou


ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
SCORES = ROOT / "predictions/missed_scores.csv"
PREDICTIONS = ROOT / "predictions/pool.json"
MANIFEST = ROOT / "data_manifest.csv"
FROZEN = EVIDENCE / "selection_lock.json"
K = 30
SEED = 243


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_digests():
    return {path.relative_to(ROOT).as_posix(): digest(path) for path in (SCORES, PREDICTIONS, MANIFEST)}


def freeze():
    pool_rows = [row for row in read_csv(SCORES) if row["role"] == "pool"]
    pool = {row["sample_id"]: float(row["missed_score"]) for row in pool_rows}
    manifest_ids = {row["sample_id"] for row in read_csv(MANIFEST) if row["role"] == "pool"}
    if len(pool_rows) != len(pool) or set(pool) != manifest_ids or len(pool) < K:
        raise ValueError("Pool scores do not match the manifest")
    ranked = sorted(pool, key=lambda sample_id: (-pool[sample_id], sample_id))
    locked = {
        "k": K, "pool_size": len(pool), "baseline_seed": SEED,
        "tie_break": "sample_id ascending",
        "verification": {"min_confidence": MIN_CONFIDENCE, "max_person_height_exclusive_px": SMALL_HEIGHT_PX,
                         "match_iou_inclusive": MATCH_IOU, "unit": "image"},
        "input_sha256": input_digests(),
        "proposed": ranked[:K],
        "baseline": random.Random(SEED).sample(sorted(pool), K),
    }
    EVIDENCE.mkdir(exist_ok=True)
    payload = json.dumps(locked, indent=2) + "\n"
    if FROZEN.exists():
        if FROZEN.read_text(encoding="utf-8") != payload:
            raise ValueError("Selection already frozen with different inputs or IDs")
    else:
        with FROZEN.open("x", encoding="utf-8") as file:
            file.write(payload)
    print(f"Frozen selection SHA-256: {digest(FROZEN)}")
    print(f"Selected {K} images per method; shared images: {len(set(locked['proposed']) & set(locked['baseline']))}")


def verify():
    locked = json.loads(FROZEN.read_text(encoding="utf-8"))
    if locked["input_sha256"] != input_digests():
        raise ValueError("A selection input changed after the lists were frozen")
    expected_rule = {"min_confidence": MIN_CONFIDENCE, "max_person_height_exclusive_px": SMALL_HEIGHT_PX,
                     "match_iou_inclusive": MATCH_IOU, "unit": "image"}
    if locked["verification"] != expected_rule:
        raise ValueError("Verification rule changed after the lists were frozen")

    pool = {row["sample_id"]: row for row in json.loads(PREDICTIONS.read_text(encoding="utf-8"))["samples"]}
    scores = {row["sample_id"]: row for row in read_csv(SCORES) if row["role"] == "pool"}
    selected_ids = set(locked["baseline"]) | set(locked["proposed"])
    labels = ROOT / "verification_only/pool_labels.json"
    annotated = {
        row["sample_id"]: row for row in json.loads(labels.read_text(encoding="utf-8"))["images"]
        if row["sample_id"] in selected_ids
    }
    if set(annotated) != selected_ids:
        raise ValueError("Some frozen IDs have no verification record")

    decisions, details = [], []
    counts = {}
    for method in ("baseline", "proposed"):
        positives = 0
        for rank, sample_id in enumerate(locked[method], start=1):
            if Path(pool[sample_id]["filepath"]).name != annotated[sample_id]["file_name"]:
                raise ValueError(f"Image and label filenames differ for {sample_id}")
            full = [
                box["bbox_xyxy"] for box in pool[sample_id]["pred_full"] if box["confidence"] >= MIN_CONFIDENCE
            ]
            small = []
            for annotation in annotated[sample_id]["annotations"]:
                box = annotation["bbox_xyxy"]
                height = round(box[3] - box[1], 6)
                if annotation["category"] == "person" and 0 < height < SMALL_HEIGHT_PX:
                    maximum = max((iou(box, prediction) for prediction in full), default=0.0)
                    small.append({"bbox_xyxy": box, "height_px": height, "max_full_iou": maximum,
                                  "missed": maximum < MATCH_IOU})
            misses = sum(box["missed"] for box in small)
            positives += bool(misses)
            decisions.append({"method": method, "rank": rank, "sample_id": sample_id,
                              "verified": str(bool(misses)).lower(), "reference": "evidence/verification.csv"})
            details.append({"method": method, "rank": rank, "sample_id": sample_id,
                            "missed_score": scores[sample_id]["missed_score"],
                            "small_gt_count": len(small), "missed_small_gt_count": misses,
                            "small_gt_boxes": json.dumps(small, separators=(",", ":"))})
        counts[method] = positives
        print(f"{method}: {positives}/{len(locked[method])} images contain a verified target miss")
    write_csv(EVIDENCE / "selected.csv", decisions)
    write_csv(EVIDENCE / "verification.csv", details)
    print(f"Difference: {(counts['proposed'] - counts['baseline']) * 100 / locked['k']:+.2f} percentage points")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("freeze", "verify"))
    args = parser.parse_args()
    if args.phase == "freeze":
        freeze()
    else:
        verify()
