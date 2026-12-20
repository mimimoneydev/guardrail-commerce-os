import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
silent = ROOT / "Guardrail-Commerce-Demo-silent.mp4"
audio = ROOT / "audio" / "narration.wav"
final = ROOT / "Guardrail-Commerce-Demo.mp4"

subprocess.run([
    FFMPEG, "-y", "-loglevel", "error",
    "-i", str(silent), "-i", str(audio),
    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
    "-map", "0:v:0", "-map", "1:a:0", "-shortest",
    "-movflags", "+faststart", str(final),
], check=True)
print(final)
