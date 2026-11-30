import csv
import json
import math
import platform
import random
import statistics
import time

import torch
from transformers import AutoImageProcessor, AutoModelForObjectDetection

from run_rtdetr import MODEL_ID, REVISION, ROOT, infer_image


SEED = 245
SAMPLE_COUNT = 12
WARMUP_COUNT = 2
THREADS = 6


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def quality_metrics():
    evidence = ROOT / "evidence"
    selection = read_csv(evidence / "selected.csv")
    details = read_csv(evidence / "verification.csv")
    locked = json.loads((evidence / "selection_lock.json").read_text(encoding="utf-8"))
    results = {}
    for method in ("baseline", "proposed"):
        selected = [row for row in selection if row["method"] == method]
        verified = [row for row in details if row["method"] == method]
        ids = [row["sample_id"] for row in selected]
        if ids != locked[method] or ids != [row["sample_id"] for row in verified]:
            raise ValueError(f"Results do not match frozen selection for {method}")
        positives = sum(row["verified"] == "true" for row in selected)
        missed_people = [int(row["missed_small_gt_count"]) for row in verified]
        if [row["verified"] == "true" for row in selected] != [count > 0 for count in missed_people]:
            raise ValueError(f"Verification flag differs from box audit for {method}")
        k = len(selected)
        results[method] = {
            "k": k, "images_with_target_error": positives,
            "images_without_target_error": k - positives,
            "precision_at_k": positives / k,
            "small_ground_truth_boxes": sum(int(row["small_gt_count"]) for row in verified),
            "missed_small_ground_truth_boxes": sum(missed_people),
        }
    proposed, baseline = (results[method]["precision_at_k"] for method in ("proposed", "baseline"))
    results["difference_percentage_points"] = (proposed - baseline) * 100
    results["relative_lift"] = proposed / baseline if baseline else None
    return results


def summarize(timings):
    ordered = sorted(timings)
    mean = statistics.mean(timings)
    return {
        "mean_ms": mean,
        "median_ms": statistics.median(timings),
        "p90_ms_nearest_rank": ordered[math.ceil(.90 * len(ordered)) - 1],
        "images_per_second": 1000 / mean,
    }


def benchmark_cpu():
    torch.set_num_threads(THREADS)
    cache = ROOT / ".runtime/rtdetr-r18"
    source = str(cache) if (cache / "model.safetensors").is_file() else MODEL_ID
    options = {"local_files_only": True} if source != MODEL_ID else {"revision": REVISION}
    processor = AutoImageProcessor.from_pretrained(source, **options)
    model = AutoModelForObjectDetection.from_pretrained(source, **options).to("cpu").eval()
    person_id = next(index for index, label in model.config.id2label.items() if label == "person")

    paths = sorted((ROOT / "dev/images").glob("*.jpg"))
    chosen = random.Random(SEED).sample(paths, SAMPLE_COUNT + WARMUP_COUNT)
    modes = {"full": False, "full_and_tiles": True}
    timings = []
    with torch.inference_mode():
        for path in chosen[:WARMUP_COUNT]:
            for use_tiles in modes.values():
                infer_image(path, processor, model, person_id, 5, use_tiles=use_tiles)
        for index, path in enumerate(chosen[WARMUP_COUNT:]):
            row = {"sample_id": path.stem}
            order = tuple(modes) if index % 2 == 0 else tuple(reversed(modes))
            for method in order:
                start = time.perf_counter_ns()
                infer_image(path, processor, model, person_id, 5, use_tiles=modes[method])
                row[f"{method}_ms"] = (time.perf_counter_ns() - start) / 1_000_000
            timings.append(row)
            print(f"Timed {index + 1}/{SAMPLE_COUNT} dev images", flush=True)

    return {
        "seed": SEED, "sample_count": SAMPLE_COUNT, "warmup_count": WARMUP_COUNT,
        "device": "cpu", "cpu": platform.processor(), "torch": str(torch.__version__),
        "intraop_threads": torch.get_num_threads(), "interop_threads": torch.get_num_interop_threads(),
        "scope": "JPEG read, preprocessing, inference, postprocessing; excludes model loading and UI",
        "modes": {method: summarize([row[f"{method}_ms"] for row in timings]) for method in modes},
        "warmup_ids": [path.stem for path in chosen[:WARMUP_COUNT]],
        "timings": timings,
    }


if __name__ == "__main__":
    result = {"quality": quality_metrics(), "cpu_timing": benchmark_cpu()}
    target = ROOT / "evidence/benchmark.json"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
    print(target)
