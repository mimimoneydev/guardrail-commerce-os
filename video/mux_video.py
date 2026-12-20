import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

silent = ROOT / "guardrail-demo-silent.mp4"
audio = ROOT / "audio" / "narration.wav"
final = ROOT / "Guardrail-Demo.mp4"

cmd = [
    FFMPEG, "-y", "-loglevel", "error",
    "-i", str(silent),
    "-i", str(audio),
    "-c:v", "copy",
    "-c:a", "aac", "-b:a", "160k",
    "-map", "0:v:0", "-map", "1:a:0",
    "-shortest",
    "-movflags", "+faststart",
    str(final),
]
subprocess.run(cmd, check=True)
print(final)
