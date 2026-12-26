"""Try every part once on a made-up 3-second video. Run by setup.ps1; leaves nothing behind."""
import subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tagger"), str(ROOT / "tools/highlight")]
part = "Python parts"
try:
    import prepare, samples, server, highlights  # noqa: F401
    import cv2, tkinter  # noqa: F401  (tkinter: the window for choosing videos)
    from openvino import Core
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        part = "video tools"
        src, out = Path(d) / "in.mp4", Path(d) / "out.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=60:d=3", "-f", "lavfi", "-i", "sine=d=3",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(src)], check=True)
        how = server.convert(src, out, 540)
        assert abs(prepare.probe_duration(out) - 3) < .2, "the test clip has the wrong length"
        v = cv2.VideoCapture(str(out)); ok, frame = v.read(); v.release()
        assert ok and frame.shape[0] == 540, "the test clip cannot be read"
        part = "ball tracker"
        Core().compile_model(str(prepare.MODEL), "CPU")
    print(f"  Everything works (video conversion: {how})")
except Exception as e:
    sys.exit(f"  Problem with the {part}: {type(e).__name__}: {e}")
