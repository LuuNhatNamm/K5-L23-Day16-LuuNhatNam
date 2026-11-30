import argparse
import csv
import importlib.util
import json
import os
import socket
import subprocess
import sys
import time
import webbrowser
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def loopback_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@contextmanager
def local_database():
    from pymongo import MongoClient
    from pymongo.errors import AutoReconnect, ServerSelectionTimeoutError

    package = importlib.util.find_spec("fiftyone")
    mongo = Path(package.origin).parent / "db/bin" / ("mongod.exe" if os.name == "nt" else "mongod")
    database = ROOT / ".runtime/fiftyone-db"
    database.mkdir(parents=True, exist_ok=True)
    log = database / "mongod.log"
    port = loopback_port()

    process = subprocess.Popen(
        [str(mongo), "--dbpath", str(database), "--bind_ip", "127.0.0.1",
         "--port", str(port), "--logpath", str(log), "--logappend"],
        creationflags=NO_WINDOW,
        stdin=subprocess.DEVNULL,
    )
    address = f"mongodb://127.0.0.1:{port}"
    try:
        with MongoClient(address, serverSelectionTimeoutMS=500) as client:
            deadline = time.monotonic() + 20
            while True:
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(f"FiftyOne's MongoDB did not start. See {log}")
                try:
                    client.admin.command("ping")
                    break
                except ServerSelectionTimeoutError:
                    time.sleep(0.2)
            os.environ["FIFTYONE_DATABASE_URI"] = address
            try:
                yield
            finally:
                try:
                    client.admin.command("shutdown")
                except AutoReconnect:
                    pass
    finally:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=5)


@contextmanager
def fiftyone_server():
    port = loopback_port()
    log = ROOT / ".runtime/fiftyone-app.log"
    with log.open("w", encoding="utf-8") as stream:
        process = subprocess.Popen(
            [sys.executable, "-m", "fiftyone.server.main", "--address", "127.0.0.1", "--port", str(port)],
            creationflags=NO_WINDOW, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + 60
            while True:
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(f"FiftyOne App did not start. See {log}")
                try:
                    with urlopen(f"http://127.0.0.1:{port}/fiftyone", timeout=2) as response:
                        if "version" in json.load(response):
                            break
                except (URLError, TimeoutError):
                    time.sleep(0.25)
            yield port, process
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)


def detection(fo, box, width, height, label):
    x1, y1, x2, y2 = box["bbox_xyxy"]
    return fo.Detection(
        label=label,
        bounding_box=[x1 / width, y1 / height, (x2 - x1) / width, (y2 - y1) / height],
        **{key: box[key] for key in ("confidence", "tile_id", "occluded", "truncated") if key in box},
    )


def load_predictions(args):
    import fiftyone as fo

    roles = ("dev", "pool") if args.role == "all" else (args.role,)
    score_file = ROOT / "predictions/missed_scores.csv"
    scores = {}
    if score_file.is_file():
        with score_file.open(encoding="utf-8", newline="") as file:
            scores = {row["sample_id"]: row for row in csv.DictReader(file)}
    ground_truth = {}
    if "dev" in roles:
        dev_labels = json.loads((ROOT / "dev/labels.json").read_text(encoding="utf-8"))
        ground_truth = {item["sample_id"]: item["annotations"] for item in dev_labels["images"]}
    dataset = fo.Dataset()
    samples = []
    for role in roles:
        predictions = json.loads((ROOT / "predictions" / f"{role}.json").read_text(encoding="utf-8"))
        for row in predictions["samples"]:
            width, height = row["width"], row["height"]
            sample = fo.Sample(
                filepath=str(ROOT / row["filepath"]),
                metadata=fo.ImageMetadata(width=width, height=height),
                tags=[role],
                sample_id=row["sample_id"],
                role=role,
            )
            for field in ("pred_full", "pred_tiles"):
                sample[field] = fo.Detections(detections=[
                    detection(fo, box, width, height, "person") for box in row[field]
                ])
            if scores:
                score = scores[row["sample_id"]]
                if score["role"] != role or score["filepath"] != row["filepath"]:
                    raise ValueError(f"Prediction score does not match {row['sample_id']}")
                sample["missed_score"] = float(score["missed_score"])
                sample["suspect_count"] = int(score["suspect_count"])
                best = []
                if score["best_bbox_xyxy"]:
                    box = {
                        "bbox_xyxy": json.loads(score["best_bbox_xyxy"]),
                        "confidence": sample["missed_score"],
                        "tile_id": int(score["best_tile_id"]),
                    }
                    best.append(detection(fo, box, width, height, "person"))
                sample["top_suspect"] = fo.Detections(detections=best)
            if role == "dev":
                sample["ground_truth"] = fo.Detections(detections=[
                    detection(fo, box, width, height, box["category"])
                    for box in ground_truth[row["sample_id"]]
                ])
            samples.append(sample)

    dataset.add_samples(samples)
    for role in roles:
        view = dataset.match_tags(role)
        print(f"{role}: {len(view)} images, {view.count('pred_full.detections')} full-image boxes, "
              f"{view.count('pred_tiles.detections')} tiled boxes", flush=True)

    if args.check:
        assert len(dataset.match_tags("dev")) == len(ground_truth)
        if scores:
            assert dataset.count("missed_score") == len(samples)
            assert dataset.count("top_suspect.detections") == sum(sample["missed_score"] > 0 for sample in samples)
        if "dev" in roles:
            assert len(dataset.match_tags("pool").exists("ground_truth")) == 0
        else:
            assert "ground_truth" not in dataset.get_field_schema()
        dataset.delete()
        return

    try:
        with fiftyone_server() as (port, server):
            url = f"http://127.0.0.1:{port}/datasets/{dataset.name}"
            print(f"FiftyOne App: {url} (Ctrl+C to stop)", flush=True)
            webbrowser.open(url, new=2)
            server.wait()
    finally:
        dataset.delete()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Import and validate without opening the app")
    parser.add_argument("--role", choices=("dev", "pool", "all"), default="all")
    args = parser.parse_args()
    try:
        with local_database():
            load_predictions(args)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
