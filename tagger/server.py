"""Local tagging page. Listens on this PC only."""
import json, math, os, re, shutil, subprocess, sys, threading, time, webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from media import convert, probe_duration

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SESSIONS, HIGHLIGHTS = ROOT / "sessions", ROOT / "highlights"
SAMPLES = ROOT / "samples"
PLAYERS = ROOT / "players.json"   # one list for every video
PORT = int(os.environ.get("TAGGER_PORT", 8765))
SINGLE = "_Single clips"
LOCK = threading.Lock()
ADDS, ADDING = [], threading.Lock()     # videos being prepared from the home screen, one at a time
CHOOSING, THUMBS = threading.Lock(), threading.Semaphore(3)
JOB = {"running": False, "done": 0, "total": 0, "message": "", "error": "", "results": []}
RESTORED = set()    # videos whose tags came back from the copy when the tagger started


class Damaged(ValueError):
    pass


def folder_of(name):
    if not re.fullmatch(r"[\w-][\w -]*", name or "") or not (SESSIONS / name / "state.json").is_file():
        raise KeyError("No such session")
    return SESSIONS / name


def parse_state(f):
    """A video's rallies and tags. Raises Damaged when the file can't be used, for example after a power cut."""
    try:
        st = json.loads(f.read_text(encoding="utf-8"))
        st["rev"], st["source"], st["duration"]
        for r in st["rallies"]:
            r["id"], r["start"], r["end"], r["kind"], r["status"], [t["player"] for t in r["tags"]]
        return st
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise Damaged("The file with this video's tags is damaged") from e


def parse_people(f):
    try:
        people = json.loads(f.read_text(encoding="utf-8"))
        [(p["id"], p["name"]) for p in people]
        return people
    except (ValueError, KeyError, TypeError) as e:
        raise Damaged("The file with your players' names is damaged") from e


def read(name):
    return parse_state(folder_of(name) / "state.json")


def readable():
    """Every video whose file can be read, with its contents. One damaged file must not stop the others."""
    for name in names():
        try:
            yield name, read(name)
        except Damaged:
            pass


def roster():
    return parse_people(PLAYERS) if PLAYERS.exists() else []


def load(name):
    return {**read(name), "players": roster()}


def suggestions(name):
    """Guesses made by the scan, kept apart from the tags: {rally id: {action, players}}."""
    f = folder_of(name) / "suggest.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def samples():
    """Screenshots to label, each with its label: a player's id, "other", "unsure" or None."""
    f = SAMPLES / "samples.json"
    if not f.exists():
        return []
    done = labels()
    return [{**s, "label": done.get(s["id"])} for s in json.loads(f.read_text(encoding="utf-8"))]


def labels():
    f = SAMPLES / "labels.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def label(data):
    with LOCK:
        sid, value = data.get("id"), data.get("label")
        if not any(s["id"] == sid for s in samples()):
            raise ValueError("No such screenshot")
        if value not in (None, "other", "unsure") and not any(p["id"] == value for p in roster()):
            raise ValueError("That player is no longer on the list. Reload the page.")
        done = labels(); done.pop(sid, None)
        if value:
            done[sid] = value
        write_json(SAMPLES / "labels.json", done)


def names():
    return sorted(f.parent.name for f in SESSIONS.glob("*/state.json"))


def home():
    """Everything the home screen shows."""
    videos, clips = [], {}
    for name in names():
        out = HIGHLIGHTS / name; exported = out.is_dir() and any(out.iterdir())
        try:
            st = read(name)
        except Damaged:
            videos.append({"name": name, "duration": 0, "done": 0, "strip": [], "missing": False, "exported": exported, "damaged": True,
                           "copy": usable(SESSIONS / name / "state.bak", parse_state)})
            continue
        rallies = st["rallies"]
        for r in rallies:
            for t in r["tags"]:
                clips[t["player"]] = clips.get(t["player"], 0) + 1
        videos.append({"name": name, "duration": st["duration"], "done": sum(r["status"] != "todo" for r in rallies),
                       "edited": (SESSIONS / name / "state.json").stat().st_mtime, "missing": not Path(st["source"]).is_file(),
                       "exported": exported, "restored": name in RESTORED,
                       "strip": [[r["start"], r["end"], "maybe" if r["status"] == "todo" and r["kind"] == "maybe" else r["status"]] for r in rallies]})
    with ADDING:
        adds = [{k: a[k] for k in ("id", "name", "state", "text", "part")} for a in ADDS]
    return {"videos": videos, "adds": adds, "players": [{**p, "clips": clips.get(p["id"], 0)} for p in roster()],
            "labels": (SAMPLES / "samples.json").exists()}


def thumb(name):
    """A picture from the end of a rally near the middle of the video. Made once, then kept."""
    folder = folder_of(name); f, video = folder / "thumb.jpg", folder / "proxy.mp4"
    with THUMBS:
        if not f.exists() or f.stat().st_mtime < video.stat().st_mtime:
            st = read(name)
            good = [r for r in st["rallies"] if r["status"] != "notrally" and r["kind"] == "auto"] or st["rallies"]
            at = max(good[len(good) // 2]["end"] - 2.5, 0) if good else st["duration"] / 2
            tmp = folder / f"thumb.{threading.get_ident()}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=640:-2", "-q:v", "4", str(tmp)],
                           stdin=subprocess.DEVNULL, capture_output=True)
            if not tmp.is_file():
                raise KeyError("No picture")
            os.replace(tmp, f)
        return f.read_bytes()


PICKER = """
import ctypes, json, sys, tkinter
from tkinter import filedialog
ctypes.windll.shcore.SetProcessDpiAwareness(1)
w = tkinter.Tk(); w.withdraw(); w.attributes('-topmost', True)
kinds = [('Videos', '*.mov *.mp4 *.m4v *.mkv *.avi *.mts *.webm'), ('All files', '*.*')]
print(json.dumps(filedialog.askopenfilenames(parent=w, title='Add videos to the Highlight tagger', initialdir=sys.argv[1] or None, filetypes=kinds)))
"""


def choose():
    """Ask with a normal Windows file window. A browser never tells a page where a file is, and copying whole games would be slow."""
    if not CHOOSING.acquire(blocking=False):
        raise ValueError("The window for choosing videos is already open. Look behind this one.")
    try:
        last = max(readable(), key=lambda x: (SESSIONS / x[0] / "state.json").stat().st_mtime, default=None)
        folder = Path(last[1]["source"]).parent if last else Path.home() / "Videos"
        r = subprocess.run([sys.executable, "-c", PICKER, str(folder) if folder.is_dir() else ""], capture_output=True, text=True)
        if r.returncode:
            raise ValueError("The window for choosing videos could not open. Drop videos on “Add volleyball videos” instead.")
        return json.loads(r.stdout)
    finally:
        CHOOSING.release()


def add_videos(paths):
    with ADDING:
        for path in map(Path, paths):
            name = re.sub(r"[^\w -]+", "_", path.stem).strip() or "video"   # the same name prepare.py gives it
            busy = any(a["name"].lower() == name.lower() and a["state"] in ("waiting", "working") for a in ADDS)
            ADDS[:] = [a for a in ADDS if a["name"].lower() != name.lower() or a["state"] in ("waiting", "working")]
            if busy:
                continue
            a = {"id": f"a{time.time_ns()}", "name": name, "path": str(path), "state": "waiting", "text": "Waiting", "part": 0, "proc": None}
            if (SESSIONS / name / "state.json").exists():
                a.update(state="failed", text="There is already a video with this name. If this is a different one, rename the file and add it again.")
            ADDS.append(a)
        if any(a["state"] == "waiting" for a in ADDS) and not any(a["state"] == "working" for a in ADDS):
            next_video()


def next_video():
    """Start the next one. Call with ADDING held."""
    a = next((a for a in ADDS if a["state"] == "waiting"), None)
    if a:
        a.update(state="working", text="Starting")
        threading.Thread(target=prepare_one, args=(a,), daemon=True).start()


STEPS = {"1": ("Making a light copy", 0, .3), "2": ("Finding the ball", .3, .85), "3": ("Finding rallies", .85, .88), "4": ("Cutting highlights", .88, 1)}


def prepare_one(a):
    """Run prepare.py and follow what it prints."""
    folder, tail, step = SESSIONS / a["name"], "", "1"
    new = not folder.exists()
    try:
        length = probe_duration(a["path"])
        with ADDING:
            if a["state"] != "working":
                return
            a["proc"] = p = subprocess.Popen([sys.executable, "-u", str(HERE / "prepare.py"), a["path"]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                             stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        for line in p.stdout:      # text mode also ends a line at the \r used for progress
            if line.strip():
                tail = line.strip()
            if m := re.match(r"([1-4])/4 ", line):
                step = m[1]
            label, lo, hi = STEPS[step]; done = 0
            if step == "1" and (m := re.search(r"time=(\d+):(\d+):([\d.]+)", line)):
                done = (int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])) / length
            elif step == "2" and (m := re.match(r"\s*(\d+) frames", line)):
                done = int(m[1]) / (length * 60)
            a["part"] = max(a["part"], lo + (hi - lo) * min(done, 1)); a["text"] = f"Step {step} of 4: {label}"
        ok = p.wait() == 0 and (folder / "state.json").is_file()
        if a["state"] == "working":
            a.update(state="ready" if ok else "failed", part=1, text="Ready" if ok else f"This video could not be prepared. {tail[-300:]}")
    except Exception as e:
        if a["state"] == "working":
            a.update(state="failed", text="This file could not be read as a video." if isinstance(e, (subprocess.CalledProcessError, ValueError)) else f"This video could not be prepared. {e}")
    finally:
        if a["state"] != "ready" and new and folder.is_dir() and not (folder / "state.json").exists():
            shutil.rmtree(folder, ignore_errors=True)     # only what this attempt left behind
        with ADDING:
            if a["state"] == "stopped":
                ADDS.remove(a)
            next_video()


def stop_adding(aid):
    """Cancel one that is waiting or being prepared, or clear one that is finished."""
    with ADDING:
        a = next((a for a in ADDS if a["id"] == aid), None)
        if a and a["state"] == "working":
            a.update(state="stopped", text="Stopping")
            if a["proc"]:
                subprocess.run(["taskkill", "/PID", str(a["proc"].pid), "/T", "/F"], capture_output=True)
        elif a and a["state"] != "stopped":
            ADDS.remove(a)


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=1, ensure_ascii=False))
        f.flush(); os.fsync(f.fileno())     # on the disk before it takes the old one's place, so a power cut can't empty it
    for wait in (.05, .1, .2, .4, None):
        try:
            return os.replace(tmp, path)
        except PermissionError:             # Windows refuses for a moment while something else reads the file
            if wait is None:
                raise
            time.sleep(wait)


def write_kept(path, data):
    """write_json for files that can't be made again: keeps the previous version next to it as .bak."""
    if path.exists():
        shutil.copyfile(path, path.with_suffix(".bak"))
    write_json(path, data)


def usable(f, parse):
    try:
        parse(f); return True
    except (OSError, Damaged):
        return False


def repair():
    """Run once at startup: put the copy back where the file itself is damaged."""
    for f, parse in [(PLAYERS, parse_people)] + [(SESSIONS / n / "state.json", parse_state) for n in names()]:
        bak = f.with_suffix(".bak")
        if not f.exists() or usable(f, parse) or not usable(bak, parse):
            continue
        os.replace(f, f.with_suffix(".damaged"))
        data = parse(bak)
        if f != PLAYERS:
            RESTORED.add(f.parent.name)
            if not data.get("players") and usable(PLAYERS, parse_people):      # a player may have been removed since the copy
                ids = {p["id"] for p in roster()}
                for r in data["rallies"]:
                    r["tags"] = [t for t in r["tags"] if t["player"] in ids]
                    if r["status"] == "tagged" and not r["tags"]:
                        r["status"] = "todo"
        write_json(f, data)


def merge_players():
    """Move players kept inside a video's own file to the shared list. The same name is the same player."""
    with LOCK:
        for name, st in readable():
            if not st.get("players"):
                continue
            people, same = roster(), {}
            for p in st["players"]:
                hit = next((x for x in people if x["name"].strip().lower() == p["name"].strip().lower()), None)
                if not hit:
                    hit = {"id": p["id"], "name": p["name"].strip()}; people.append(hit)
                same[p["id"]] = hit["id"]
            for r in st["rallies"]:
                tags = {same[t["player"]]: {**t, "player": same[t["player"]]} for t in reversed(r["tags"])}
                r["tags"] = list(tags.values())[::-1]
            st.update(players=[], rev=st["rev"] + 1)
            write_kept(PLAYERS, people); write_kept(folder_of(name) / "state.json", st)


def change_player(data):
    """Add, rename or remove a player for every video."""
    with LOCK:
        people, op = roster(), data.get("op")
        who = next((p for p in people if p["id"] == data.get("id")), None)
        if op != "add" and not who:
            raise ValueError("That player is no longer on the list")
        if op in ("add", "rename"):
            name = " ".join(str(data.get("name", "")).split())[:40]
            if not name:
                raise ValueError("Type a name first")
            if any(p is not who and p["name"].lower() == name.lower() for p in people):
                raise ValueError("That name is already on the list")
            if op == "add":
                people.append({"id": f"p{time.time_ns() // 1000}", "name": name})
            else:
                who["name"] = name
        elif op == "remove":
            for name, st in readable():
                hit = False
                for r in st["rallies"]:
                    keep = [t for t in r["tags"] if t["player"] != who["id"]]
                    if len(keep) != len(r["tags"]):
                        hit, r["tags"] = True, keep
                        if not keep:
                            r["status"] = "todo"
                if hit:
                    st["rev"] += 1; write_kept(folder_of(name) / "state.json", st)
            if (SAMPLES / "labels.json").exists():
                write_json(SAMPLES / "labels.json", {k: v for k, v in labels().items() if v != who["id"]})
            people.remove(who)
        else:
            raise ValueError("Unknown change")
        write_kept(PLAYERS, people)
        return people


def clip_counts(pid):
    """How many clips a player is tagged on, per video."""
    n = {name: sum(any(t["player"] == pid for t in r["tags"]) for r in st["rallies"]) for name, st in readable()}
    return {k: v for k, v in n.items() if v}


def span(r, mode="highlight"):
    """Start and end of a clip: the highlight itself, or the whole rally around it."""
    a, b = r.get("full") or (r["start"], r["end"])
    return (min(a, r["start"]), max(b, r["end"])) if mode == "full" else (r["start"], r["end"])


def save(name, new):
    """Only rallies come from the page. A stale tab cannot overwrite newer tags."""
    with LOCK:
        cur = read(name)
        if new.get("rev") != cur["rev"]:
            return None
        ids = {p["id"] for p in roster()}
        if len({r["id"] for r in new["rallies"]}) != len(new["rallies"]):
            raise ValueError("Two highlights have the same id")
        for r in new["rallies"]:
            if r.get("status") not in ("todo", "tagged", "skipped", "notrally") or r.get("kind") not in ("auto", "maybe", "manual") or not isinstance(r.get("tags"), list):
                raise ValueError("A highlight is not valid")
            r["start"], r["end"] = float(r["start"]), float(r["end"])
            if r.get("full"):
                a, b = r["full"]; r["full"] = [float(a), float(b)]
            a, b = span(r, "full")
            if not (r["start"] < r["end"] and 0 <= a < b <= cur["duration"] + 0.1):
                raise ValueError("Highlight times are out of range")
            if any(t["player"] not in ids for t in r["tags"]):
                raise ValueError("A tagged player is no longer on the list. Reload the page.")
        cur.update(rallies=sorted(new["rallies"], key=lambda r: r["start"]), rev=cur["rev"] + 1)
        write_kept(folder_of(name) / "state.json", cur)
        return cur["rev"]


def safe(text):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", text).strip(" .")[:60] or "player"
    return s + "_" if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)", s) else s


def clock(t, sep=":"):
    """Whole seconds as m:ss, or h:mm:ss from an hour on."""
    h, m, s = t // 3600, t % 3600 // 60, t % 60
    parts = [str(h), f"{m:02d}", f"{s:02d}"] if h else [str(m), f"{s:02d}"]
    return sep.join(parts) if sep == ":" else "".join(a + b for a, b in zip(parts, "hms" if h else "ms"))


def original_span(st, a, b):
    """Times in the video as recorded, rounded outwards so nothing is cut off."""
    off = st.get("offset", 0)
    return math.floor(a + off + 0.001), math.ceil(b + off - 0.001)


def recorded(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=com.apple.quicktime.creationdate",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        d = datetime.strptime(r.stdout.strip(), "%Y-%m-%dT%H:%M:%S%z")
        return f"{d:%A} {d.day} {d:%B %Y}, {d.hour % 12 or 12}:{d:%M %p}"
    except ValueError:
        return ""


def put_back(aside, out):
    """Return earlier exports that were moved aside by an export that did not finish."""
    for f in [f for f in aside.rglob("*") if f.is_file()]:
        dst = out / f.relative_to(aside)
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True); os.replace(f, dst)
    shutil.rmtree(aside, ignore_errors=True)


def swap_in(stage, aside, out, old, new):
    """Replace the old files with the finished new ones. If one can't be replaced, everything goes back as it was."""
    placed, rel = [], ""
    try:
        for rel in dict.fromkeys(old + new):
            f, dst = out / rel, aside / rel
            if f.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True); os.replace(f, dst)
            elif f.exists():
                raise RuntimeError(f"There is a folder where “{rel}” should go. Move it, then export again.")
        for rel in new:
            (out / rel).parent.mkdir(exist_ok=True); os.replace(stage / rel, out / rel); placed.append(rel)
    except Exception as e:
        for done in placed:
            (out / done).unlink(missing_ok=True)
        put_back(aside, out)
        if isinstance(e, PermissionError):
            raise RuntimeError(f"“{rel}” could not be replaced. If it is open in a video player, close it and export again.") from e
        raise
    shutil.rmtree(aside, ignore_errors=True)
    for d in {(out / rel).parent for rel in old} - {out}:
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()


def export(name, mode, chosen=None):
    """mode: "highlight" or "full". chosen: ids of the players to export, or None for everyone."""
    stage, manifest = SESSIONS / name / "new", SESSIONS / name / "exported.json"
    try:
        st = load(name)
        src = Path(st["source"])
        if not src.is_file():
            raise RuntimeError(f"The original video is missing: {src}")
        out, cache = HIGHLIGHTS / name, SESSIONS / name / "clips"
        out.mkdir(parents=True, exist_ok=True); cache.mkdir(exist_ok=True)
        jobs, need, used = [], {}, set()
        for p in st["players"]:
            label = safe(p["name"]); base, n = label, 2
            while label.lower() in used:
                label = f"{base} {n}"; n += 1
            used.add(label.lower())
            if chosen is not None and p["id"] not in chosen:
                continue
            clips = []
            for r in st["rallies"]:
                tags = [t for t in r["tags"] if t["player"] == p["id"]]
                if r["status"] != "tagged" or not tags:
                    continue
                start, end = span(r, mode)
                key = f"{round(start*1000):09d}_{round(end*1000):09d}.mp4"
                need[key] = (start, end)
                acts = "-".join(dict.fromkeys(t["action"] for t in tags if t.get("action"))) or "highlight"
                a, b = original_span(st, start, end)
                clips.append((key, f"{len(clips)+1:02d}_{safe(acts)}_{clock(a, '')}-{clock(b, '')}.mp4",
                              f"{len(clips)+1:>2}.  {clock(a)} - {clock(b)}   {acts}"))
            if clips:
                jobs.append((p["name"], label, clips))
        if not jobs:
            raise RuntimeError("No tagged highlights for the chosen players." if chosen is not None else "No tagged highlights yet.")
        JOB.update(total=len(need) + len(jobs))
        for key, (a, b) in need.items():
            JOB["message"] = f"Cutting clip {JOB['done']+1} of {len(need)}"
            if not (cache / key).exists():
                tmp = cache / f"partial_{key}"
                convert(src, tmp, 1080, a, b - a, cfr=True, qp=20); tmp.replace(cache / key)
            JOB["done"] += 1
        # Everything is made in a folder of its own first, so a problem on the way leaves the last export untouched.
        aside = SESSIONS / name / "old"
        put_back(aside, out); shutil.rmtree(stage, ignore_errors=True)
        original = Path(st.get("original") or src)
        when, new = recorded(original) if original.is_file() else "", []
        for who, label, clips in jobs:
            JOB["message"] = f"Making the reel for {who}"
            d = stage / label; d.mkdir(parents=True)
            for key, fname, _ in clips:
                shutil.copyfile(cache / key, d / fname)
            times, reel = f"{label} - clip times.txt", f"{label} - all highlights.mp4"
            head = [f"{who} - clip times", "", f"Original video: {original.name}"] + ([f"Recorded: {when}"] if when else [])
            (d / times).write_text("\n".join(head + ["", "Start - end in the original video:", ""] + [c[2] for c in clips]) + "\n",
                                   encoding="utf-8-sig")
            listing = SESSIONS / name / "concat.txt"
            listing.write_text("".join(f"file 'clips/{k}'\n" for k, *_ in clips), encoding="utf-8")
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                                "-movflags", "+faststart", str(d / reel)], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(r.stderr[-500:])
            new += [f"{label}/{x}" for x in (*(c[1] for c in clips), times, reel)]
            JOB["done"] += 1
            JOB["results"].append({"player": who, "clips": len(clips)})
        # Replace only files this tool wrote last time, and leave players who were not chosen alone.
        JOB["message"] = "Saving"
        redo, before = {label.lower() for _, label, _ in jobs}, json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else []
        old = [rel for rel in before if chosen is None or rel.split("/")[0].lower() in redo]
        write_json(manifest, list(dict.fromkeys(before + new)))     # if this stops half way, the next export still knows every file
        try:
            swap_in(stage, aside, out, old, new)
        except Exception:
            write_json(manifest, before); raise
        write_json(manifest, [rel for rel in before if rel not in old] + new)
        JOB["message"] = f"Saved to {out}"
    except Exception as e:
        JOB["error"] = str(e).rstrip(". ") + "." + (" Your last export is unchanged." if manifest.exists() else "")
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        JOB["running"] = False


def find_clip(st, clip):
    """The player and rally for a single-clip export."""
    p = next((p for p in st["players"] if p["id"] == clip.get("player")), None)
    r = next((r for r in st["rallies"] if r["id"] == clip.get("rally")), None)
    tag = p and r and next((t for t in r["tags"] if t["player"] == p["id"]), None)
    if not tag:
        raise ValueError("That clip is no longer tagged for this player")
    return p, r, tag


def export_one(name, mode, clip):
    """Save one clip to its own folder. Player exports never touch that folder."""
    try:
        st = load(name)
        p, r, tag = find_clip(st, clip)
        src = Path(st["source"])
        if not src.is_file():
            raise RuntimeError(f"The original video is missing: {src}")
        out, cache = HIGHLIGHTS / name / SINGLE, SESSIONS / name / "clips"
        out.mkdir(parents=True, exist_ok=True); cache.mkdir(exist_ok=True)
        start, end = span(r, mode)
        cut = cache / f"{round(start*1000):09d}_{round(end*1000):09d}.mp4"
        JOB.update(total=1, message="Cutting the clip")
        if not cut.exists():
            tmp = cache / f"partial_{cut.name}"
            convert(src, tmp, 1080, start, end - start, cfr=True, qp=20); tmp.replace(cut)
        a, b = original_span(st, start, end)
        dst = out / f"{safe(p['name'])}_{safe(tag.get('action') or 'highlight')}_{clock(a, '')}-{clock(b, '')}.mp4"
        shutil.copyfile(cut, dst)
        JOB.update(done=1, message=f"Saved {dst.name}")
    except Exception as e:
        JOB["error"] = str(e)
    finally:
        JOB["running"] = False


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(data)

    def handle_any(self, fn):
        try:
            if self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
                self.close_connection = True
                return self.reply(403, {"error": "Local use only"})
            fn([unquote(x) for x in urlparse(self.path).path.strip("/").split("/")])
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True
        except KeyError as e:
            self.reply(404, {"error": str(e.args[0]) if e.args else "Not found"})
        except (ValueError, TypeError, AttributeError) as e:
            self.reply(400, {"error": str(e)})
        except Exception as e:      # always answer: without one the page thinks the tagger was closed
            self.reply(500, {"error": f"Windows could not read or write a file. Check that the disk isn't full. ({e.strerror or e})" if isinstance(e, OSError) else str(e)})

    def do_GET(self):
        self.handle_any(self.get)

    def do_POST(self):
        self.handle_any(self.post)

    def get(self, p):
        if p == [""]:
            self.reply(200, (HERE / "page.html").read_bytes(), "text/html; charset=utf-8")
        elif p == ["icon.ico"]:
            self.reply(200, (HERE / "icon.ico").read_bytes(), "image/x-icon")
        elif p == ["api", "home"]:
            self.reply(200, home())
        elif p[0] == "thumb" and len(p) == 2:
            self.reply(200, thumb(p[1]), "image/jpeg")
        elif p == ["api", "sessions"]:
            self.reply(200, names())
        elif p[:2] == ["api", "state"] and len(p) == 3:
            self.reply(200, load(p[2]))
        elif p[:2] == ["api", "suggestions"] and len(p) == 3:
            self.reply(200, suggestions(p[2]))
        elif p == ["api", "export"]:
            self.reply(200, JOB)
        elif p[:2] == ["api", "clips"] and len(p) == 3:
            self.reply(200, clip_counts(p[2]))
        elif p == ["api", "samples"]:
            self.reply(200, samples())
        elif p == ["api", "players"]:
            self.reply(200, roster())
        elif p[0] == "sample" and len(p) == 2 and re.fullmatch(r"[\w-]+(\.scene)?\.jpg", p[1]):
            f = SAMPLES / "img" / p[1]
            self.reply(200, f.read_bytes(), "image/jpeg") if f.is_file() else self.reply(404, {"error": "Not found"})
        elif p[0] == "video" and len(p) == 2:
            self.video(folder_of(p[1]) / "proxy.mp4")
        else:
            self.reply(404, {"error": "Not found"})

    def video(self, path):
        size = path.stat().st_size
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        a, b = 0, size - 1
        if m and any(m.groups()):
            if m[1]:
                a, b = int(m[1]), min(int(m[2] or size - 1), size - 1)
            else:
                a = max(0, size - int(m[2]))
            if a > b:
                self.send_response(416); self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0"); self.end_headers(); return
        self.send_response(206 if m else 200)
        if m:
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(b - a + 1)); self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(a); left = b - a + 1
                while left and (chunk := f.read(min(1 << 20, left))):
                    self.wfile.write(chunk); left -= len(chunk)
        except OSError:             # too late for an error message, the video has started
            self.close_connection = True

    def post(self, p):
        # Requiring JSON stops other websites from posting here.
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.reply(415, {"error": "JSON only"})
        data = json.loads(body or b"{}")
        if p[:2] == ["api", "state"] and len(p) == 3:
            rev = save(p[2], data)
            self.reply(200, {"rev": rev}) if rev else self.reply(409, {"error": "Changed in another tab"})
        elif p == ["api", "samples"]:
            label(data); self.reply(200, {})
        elif p == ["api", "players"]:
            self.reply(200, change_player(data))
        elif p == ["api", "export"]:
            clip = data.get("clip")
            if clip is not None:
                find_clip(load(data["session"]), dict(clip))
            chosen = data.get("players")
            if chosen is not None:
                known = {p["id"] for p in load(data["session"])["players"]}
                if not isinstance(chosen, list) or not chosen or any(c not in known for c in chosen):
                    raise ValueError("Choose at least one player from this video")
            folder_of(data["session"])
            with LOCK:
                if JOB["running"]:
                    return self.reply(409, {"error": "An export is already running"})
                JOB.update(running=True, done=0, total=0, message="Starting", error="", results=[])
            job = (export_one, clip) if clip is not None else (export, chosen)
            threading.Thread(target=job[0], args=(data["session"], data.get("mode"), job[1]), daemon=False).start()
            self.reply(202, JOB)
        elif p == ["api", "adds"]:
            if "stop" in data:
                stop_adding(data["stop"])
            else:
                add_videos(choose())
            self.reply(200, home())
        elif p == ["api", "open"]:
            folder_of(data["session"]); d = HIGHLIGHTS / data["session"] / (SINGLE if data.get("single") else "")
            if not d.is_dir():
                raise KeyError("Nothing exported yet")
            os.startfile(d); self.reply(200, {})
        else:
            self.reply(404, {"error": "Not found"})


if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}/"
    try:
        ThreadingHTTPServer.allow_reuse_address = False   # otherwise Windows lets two taggers share the port
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        print("The tagger is already running."); webbrowser.open(url); sys.exit()
    repair(); merge_players()
    print(f"Tagger running at {url}\nClose this window to stop it.")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("Tagger stopped.")
