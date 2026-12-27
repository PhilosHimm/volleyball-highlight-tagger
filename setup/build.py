"""Make "Highlight tagger setup.zip", the package for another Windows PC:  python setup/build.py

It holds committed code only (git archive), plus the parts of the ball tracker that are used, with its licence.
No videos, tags, names or trained models can get in.
"""
import io, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKER = "fast-volleyball-tracking-inference"
COMMIT = "c3864156a4dfbd5af3f00f427ab0fc4bfe7af5b5"
PARTS = ["src/*.py", "ov/VballNetGridV3_seq9_grayscale_20260908_225156.*", "ov/RAVEL-VB-013-9f.*", "pyproject.toml", "uv.lock", ".python-version", "LICENSE"]
OUT, TOP = ROOT / "Highlight tagger setup.zip", "Highlight tagger setup"
README = """Highlight tagger

1. Double-click Setup.bat and follow it. It takes 5 to 15 minutes, mostly downloading.
   If Windows shows "Windows protected your PC", choose More info, then Run anyway.
2. Open "Highlight tagger" on your desktop and choose Add video. Getting a video ready takes about as long as the video.
   You can also drop videos on "Add volleyball videos" on your desktop.
3. Open the video from the home screen to tag players and export clips.

It runs on this PC only. Your videos are not uploaded.
Run Setup.bat from a newer package to update. Your games, tags and clips are kept.
Keep your original videos where they are: exported clips are cut from them.
"""


def files(repo, commit, paths=()):
    data = subprocess.run(["git", "-C", str(repo), "-c", "core.autocrlf=false", "archive", "--format=zip", commit, "--", *paths], capture_output=True, check=True).stdout
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}


if subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip():
    print("Note: changes that are not committed are left out.")
own = files(ROOT, "HEAD")
tracker = files(ROOT / TRACKER, COMMIT, [f":(glob){p}" for p in PARTS])
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    # Windows needs its own line endings in .bat files
    bat = lambda b: b.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    z.writestr(f"{TOP}/Setup.bat", bat(own["setup/Setup.bat"]))
    z.writestr(f"{TOP}/Read me first.txt", bat(README.encode()))
    for name, data in {**own, **{f"{TRACKER}/{k}": v for k, v in tracker.items()}}.items():
        if name not in ("setup/Setup.bat", ".gitignore", "CLAUDE.md", "PRODUCT.md"):
            z.writestr(f"{TOP}/files/{name}", bat(data) if name.endswith(".bat") else data)
print(f"{OUT}  {OUT.stat().st_size / 1e6:.0f} MB, {len(own) + len(tracker)} files")
