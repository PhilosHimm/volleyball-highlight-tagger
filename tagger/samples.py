"""Pick clear screenshots of people from every prepared video, for you to label by player.

    python samples.py [--per-video 30] [SESSION ...]

Labels live in samples/labels.json and are kept when screenshots are picked again.
"""
import argparse, json, os, re, sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REPO = Path(os.environ.get("TAGGER_REPO", ROOT / "fast-volleyball-tracking-inference"))
SESSIONS, SAMPLES = ROOT / "sessions", ROOT / "samples"
sys.path.insert(0, str(REPO / "src"))
sys.modules["openvino_telemetry"] = None  # OpenVINO works without it, and nothing is reported to Intel or Google
from inference_player_ball_openvino import RavelVBOpenVINO, decode_batch  # noqa: E402

MIN_HEIGHT = 0.14     # of the picture: smaller people are too hard to recognise
PER_MOMENT = 3


def people(model, frames):
    """Boxes (x0, y0, x1, y1 in pixels, score) in the middle one of nine frames."""
    clip = np.stack([model.preprocess(f) for f in frames])[None]
    h, w = frames[0].shape[:2]
    out = decode_batch(model.infer(clip)[0], 0.5, model.ball_width, model.ball_height)[0]
    return [p for p in out if p["class_name"] == "player" and int(p["frame_slot"]) == len(frames) // 2], w, h


def boxes(found, w, h):
    return [[float(v) * k for v, k in zip(p["bbox_xyxy_norm"], (w, h, w, h))] for p in found]


def clear(bs, w, h):
    """People who are big enough, fully in the picture and not hidden by someone else."""
    good = []
    for i, (x0, y0, x1, y1) in enumerate(bs):
        if y1 - y0 < MIN_HEIGHT * h or x0 < 4 or x1 > w - 4 or y0 < 4 or y1 > h - 4 or (x1 - x0) > 1.1 * (y1 - y0):
            continue
        area, hidden = (x1 - x0) * (y1 - y0), 0
        for j, (a0, b0, a1, b1) in enumerate(bs):
            if j != i:
                hidden = max(hidden, max(0, min(x1, a1) - max(x0, a0)) * max(0, min(y1, b1) - max(y0, b0)) / area)
        if hidden < 0.2:
            good.append((x0, y0, x1, y1))
    return good


def pick(model, name, want):
    st = json.loads((SESSIONS / name / "state.json").read_text(encoding="utf-8"))
    sure = [r for r in st["rallies"] if r["kind"] == "auto" and r["status"] != "notrally"] or st["rallies"]
    cap, got = cv2.VideoCapture(str(SESSIONS / name / "proxy.mp4")), []
    n = max(1, round(want / 2))
    moments = [sure[i] for i in dict.fromkeys(np.linspace(0, len(sure) - 1, n).astype(int))]
    for k, r in enumerate(moments):
        t = r["start"] + 2.2 if k % 2 == 0 else (r["start"] + r["end"]) / 2
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        frames = [f for ok, f in (cap.read() for _ in range(9)) if ok]
        if len(frames) < 9:
            continue
        found, w, h = people(model, frames)
        good = clear(boxes(found, w, h), w, h)
        # A mix of near and far people, not only the biggest.
        good.sort(key=lambda b: b[1] - b[3]); good = good[::max(1, len(good) // PER_MOMENT)][:PER_MOMENT]
        for b in good:
            got.append((t, [round(v) for v in b], frames[4]))
    if len(got) > want:
        got = [got[i] for i in np.linspace(0, len(got) - 1, want).astype(int)]
    img, out = SAMPLES / "img", []
    img.mkdir(parents=True, exist_ok=True)
    for t, (x0, y0, x1, y1), f in got:
        sid = f"{re.sub(r'[^A-Za-z0-9]+', '-', name)}-{round(t*100)}-{x0}-{y0}"
        px, py = round((x1 - x0) * .15), round((y1 - y0) * .06)
        cv2.imwrite(str(img / f"{sid}.jpg"), f[max(0, y0-py):y1+py, max(0, x0-px):x1+px], [cv2.IMWRITE_JPEG_QUALITY, 93])
        scene = f.copy(); cv2.rectangle(scene, (x0-4, y0-4), (x1+4, y1+4), (46, 208, 255), 4)
        cv2.imwrite(str(img / f"{sid}.scene.jpg"), cv2.resize(scene, (960, 540), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 85])
        out.append({"id": sid, "video": name, "t": round(t, 2), "box": [x0, y0, x1, y1]})
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument("sessions", nargs="*"); a.add_argument("--per-video", type=int, default=30)
    a = a.parse_args()
    names = a.sessions or sorted(p.parent.name for p in SESSIONS.glob("*/state.json") if not p.parent.name.startswith("test"))
    model = RavelVBOpenVINO(REPO / "ov/RAVEL-VB-013-9f.xml", 0, "LATENCY", "CPU")
    file, labels = SAMPLES / "samples.json", SAMPLES / "labels.json"
    old = json.loads(file.read_text(encoding="utf-8")) if file.exists() else []
    done = set(json.loads(labels.read_text(encoding="utf-8"))) if labels.exists() else set()
    keep = [s for s in old if s["video"] not in names or s["id"] in done]
    per = {n: pick(model, n, a.per_video) for n in names}
    for n, s in per.items():
        print(f"{n}: {len(s)} screenshots", flush=True)
    # One from each video in turn, so stopping early still covers every game.
    mixed = [s[i] for i in range(max(map(len, per.values()), default=0)) for s in per.values() if i < len(s)]
    have = {s["id"] for s in keep}
    tmp = file.with_suffix(".tmp"); SAMPLES.mkdir(exist_ok=True)
    tmp.write_text(json.dumps(keep + [s for s in mixed if s["id"] not in have], indent=1), encoding="utf-8"); os.replace(tmp, file)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
