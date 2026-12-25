"""ffmpeg helpers: GPU path first (Vulkan decode + AMD encode), software fallback."""
import subprocess

AAC = ["-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]


def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def convert(src, dst, height, start=None, length=None, cfr=False, qp=23, progress=False):
    """Write an SDR H.264 MP4 with sound. Returns the name of the path that worked."""
    seek = [] if start is None else ["-ss", f"{start:.3f}"]
    span = [] if length is None else ["-t", f"{length:.3f}"]
    timing = ["-fps_mode", "cfr", "-r", "60000/1001"] if cfr else ["-fps_mode", "passthrough"]
    sdr = f"libplacebo=w=-2:h={height}:colorspace=bt709:color_primaries=bt709:color_trc=bt709:format=yuv420p"
    amf = ["-c:v", "h264_amf", "-rc", "cqp", "-qp_i", str(qp), "-qp_p", str(qp), "-bf", "0"]
    x264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(qp - 2), "-bf", "0"]
    vk = ["-init_hw_device", "vulkan=v", "-hwaccel", "vulkan", "-hwaccel_device", "v", "-hwaccel_output_format", "vulkan"]
    plans = [("gpu", vk, sdr + ",hwdownload,format=yuv420p", amf),
             ("gpu-filter", ["-init_hw_device", "vulkan=v"], sdr, x264),
             ("software", [], f"scale=-2:{height},format=yuv420p", x264)]
    err = ""
    for name, pre, vf, enc in plans:
        cmd = ["ffmpeg", "-v", "error", "-y", *(["-stats"] if progress else []), *pre, *seek, "-i", str(src), *span,
               "-map", "0:v:0", "-map", "0:a:0?", "-vf", vf, *enc, "-g", "30", *timing, *AAC,
               "-video_track_timescale", "60000", "-movflags", "+faststart", str(dst)]
        r = subprocess.run(cmd, stderr=None if progress else subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
        if r.returncode == 0:
            return name
        err = r.stderr or "see messages above"
    raise RuntimeError(f"ffmpeg could not convert {src}: {err[-600:]}")
