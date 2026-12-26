"""Find the highlights in a video and create a tagging session.

    python prepare.py VIDEO [VIDEO ...] [--redo]
"""
import argparse, contextlib, json, msvcrt, queue, re, shutil, subprocess, sys, threading, time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / "fast-volleyball-tracking-inference"
SESSIONS = ROOT / "sessions"
HIGHLIGHTER = ROOT / "tools/highlight/highlights.py"
MODEL = REPO / "ov/VballNetGridV3_seq9_grayscale_20260908_225156.xml"
sys.path.insert(0, str(REPO / "src"))
sys.modules["openvino_telemetry"] = None  # OpenVINO works without it, and nothing is reported to Intel or Google
import inference_openvino_seq_gray_v2 as det  # noqa: E402
from media import convert, probe_duration  # noqa: E402

JOIN_GAP = 2.0      # rally pieces closer than this are one rally
MAYBE_MIN = 3.5     # doubtful stretches at least this long are offered as "maybe"
NEAR_SCORE = 3      # the classifier calls it a rally from 5
PAD_BEFORE, PAD_AFTER = 2.0, 1.5


COPIES, SEARCHES = 3, 2   # how many videos may do each heavy step at once (measured on this PC)


@contextlib.contextmanager
def turn(step, places):
    """Wait for a free place, so several videos can be prepared side by side. Windows frees it if we crash."""
    SESSIONS.mkdir(exist_ok=True)
    files, held, told = [open(SESSIONS / f".{step}-{i}.lock", "a+b") for i in range(places)], None, False
    try:
        while held is None:
            for f in files:
                try:
                    f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); held = f; break
                except OSError:
                    pass
            else:
                if not told:
                    print("  waiting for another video to finish this step", flush=True); told = True
                time.sleep(2)
        yield
    finally:
        if held:
            held.seek(0); msvcrt.locking(held.fileno(), msvcrt.LK_UNLCK, 1)
        for f in files:
            f.close()


def detect(proxy, csv):
    """Ball position per frame, in 1920x1080 coordinates. Decoding runs in its own thread."""
    model, _, out, p = det.load_model(MODEL, "CPU")
    w, h, seq = p["input_width"], p["input_height"], p["seq"]
    q, failure = queue.Queue(maxsize=12), []

    def reader():
        try:
            cap, buf = cv2.VideoCapture(str(proxy)), []
            while True:
                ok, f = cap.read()
                if not ok:
                    break
                buf.append(f)
                if len(buf) == seq:
                    q.put(np.asarray([det.preprocess_frames(buf, h, w)], np.float32)); buf = []
            q.put(len(buf))
        except Exception as e:
            failure.append(e); q.put(0)

    threading.Thread(target=reader, daemon=True).start()
    rows, t0 = [], time.time()
    while not isinstance(x := q.get(), int):
        for vis, px, py, _ in det.decode_predictions(model(x)[out][0], p, 0.5):
            rows.append((len(rows), vis, int(px * 1920 / w) if vis else -1, int(py * 1080 / h) if vis else -1, 10 if vis else 0))
        if len(rows) % 450 == 0:
            print(f"  {len(rows)} frames, {len(rows)/(time.time()-t0):.0f} per second", end="\r", flush=True)   # the home screen reads this
    if failure:
        raise failure[0]
    rows += [(len(rows) + i, 0, -1, -1, 0) for i in range(x)]
    print(f"  {len(rows)} frames, {len(rows)/(time.time()-t0):.0f} per second")
    pd.DataFrame(rows, columns=["Frame", "Visibility", "X", "Y", "Radius"]).to_csv(csv, index=False)
    return len(rows)


def frame_times(proxy):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                          "-of", "csv=p=0", str(proxy)], capture_output=True, text=True, check=True).stdout
    return sorted(float(x.strip(",")) for x in out.split() if x.strip(",") not in ("", "N/A"))


def join(spans, gap):
    out = []
    for s, e in sorted(spans):
        if out and s - out[-1][1] <= gap:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


def build_rallies(tracks_dir, times, duration):
    sure, doubt, near = [], [], []
    for f in sorted(Path(tracks_dir).glob("track_*.json")):
        t = json.loads(f.read_text(encoding="utf-8"))
        last = len(times) - 1
        span = (times[min(t["start_frame"], last)], times[min(t["last_frame"], last)])
        c = t["rally_classification"]
        (sure if c["is_rally"] else doubt).append(span)
        if not c["is_rally"] and c["score"] >= NEAR_SCORE:
            near.append(span)
    # An almost-rally that runs straight on from a rally is the end of it, not a new one.
    for s, e in sorted(near):
        if any(a < s <= b + 1.0 for a, b in sure):
            sure.append((s, e))
    sure = join(sure, JOIN_GAP)
    # A doubtful stretch only counts where no rally already covers it.
    maybe = [(s, e) for s, e in join(doubt, 0.5)
             if e - s >= MAYBE_MIN and not any(s < b + JOIN_GAP and e > a - JOIN_GAP for a, b in sure)]
    found = sorted([(s, e, "auto") for s, e in sure] + [(s, e, "maybe") for s, e in maybe])
    return [{"id": f"r{i+1}", "start": round(max(0, s - PAD_BEFORE), 2), "end": round(min(duration, e + PAD_AFTER), 2),
             "kind": k, "status": "todo", "tags": []} for i, (s, e, k) in enumerate(found)]


def prepare(video, redo):
    video = Path(video).resolve()
    if not video.is_file():
        raise SystemExit(f"Not found: {video}")
    name = re.sub(r"[^\w -]+", "_", video.stem).strip() or "video"
    folder = SESSIONS / name
    state, new = folder / "state.json", folder / "state.new.json"   # the page only lists videos that have a state.json
    if state.exists() and not redo:
        print(f"{name}: already prepared, your tags are kept. Use --redo to find highlights again."); return
    folder.mkdir(parents=True, exist_ok=True)
    print(f"{name}\n1/4 Making a light copy for the browser"); t0 = time.time()
    proxy = folder / "proxy.mp4"
    tmp = folder / "proxy.partial.mp4"
    with turn("copy", COPIES):
        how = convert(video, tmp, 720, progress=True)
    tmp.replace(proxy)
    t1 = time.time(); print(f"  {t1-t0:.0f}s ({how})\n2/4 Finding the ball")
    with turn("ball", SEARCHES):
        n = detect(proxy, folder / "ball.csv")
    t2 = time.time()
    times, duration = frame_times(proxy), probe_duration(proxy)
    if abs(len(times) - n) > 2:
        raise RuntimeError(f"Frame count mismatch: {len(times)} in the file, {n} decoded")
    print("3/4 Finding rallies")
    work = folder / "work"
    shutil.rmtree(work, ignore_errors=True); (work / "session").mkdir(parents=True)
    shutil.copy(folder / "ball.csv", work / "session/ball.csv")
    r = subprocess.run([sys.executable, str(REPO / "src/track_calculator.py"), "--csv_path", str(work / "session/ball.csv"),
                        "--output_dir", str(work), "--fps", f"{len(times)/duration:.3f}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    rallies = build_rallies(work / "session/tracks", times, duration)
    data = {"rev": 1, "name": name, "source": str(video), "duration": duration, "players": [], "rallies": rallies}
    new.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    sure = sum(x["kind"] == "auto" for x in rallies)
    print(f"  {sure} rallies and {len(rallies)-sure} maybes\n4/4 Cutting each rally down to its highlight", flush=True)
    with turn("highlight", SEARCHES):
        r = subprocess.run([sys.executable, str(HIGHLIGHTER), "make", name, new.name])
    if r.returncode:
        print("  That step failed, so each clip shows the full rally instead. You can still tag and export.")
    if state.exists():   # --redo: read it only now, so tags made while this was running are in the backup too
        old = json.loads(state.read_text(encoding="utf-8")); data = json.loads(new.read_text(encoding="utf-8"))
        shutil.copy(state, folder / f"state.backup-{time.strftime('%Y%m%d-%H%M%S')}.json")
        data.update(players=old["players"], rev=old["rev"] + 1)   # a page still open on the old version cannot save over this
        new.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    new.replace(state)
    print(f"  Total {time.time()-t0:.0f}s (copy {t1-t0:.0f}, ball {t2-t1:.0f})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(); a.add_argument("videos", nargs="+"); a.add_argument("--redo", action="store_true")
    a = a.parse_args()
    for v in a.videos:
        prepare(v, a.redo)
