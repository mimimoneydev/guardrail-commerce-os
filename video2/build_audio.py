import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "audio"
AUDIO.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VOICE = "en-US-GuyNeural"
GAP = 0.3


def duration(path):
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def silence(path, seconds, rate=24000):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"\x00\x00" * int(rate * seconds))


def concat(paths, output):
    with wave.open(str(paths[0]), "rb") as first:
        params = first.getparams()
    with wave.open(str(output), "wb") as out:
        out.setparams(params)
        for path in paths:
            with wave.open(str(path), "rb") as wf:
                out.writeframes(wf.readframes(wf.getnframes()))


def sentences(text):
    parts, current = [], ""
    for word in text.split():
        current += (" " if current else "") + word
        if word.endswith((".", "!", "?")) and len(current) > 30:
            parts.append(current)
            current = ""
    if current:
        parts.append(current)
    return parts


def ts(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    scenes = json.loads((ROOT / "scenes.json").read_text())
    wavs, timings, captions = [], [], []
    cursor = 0.0

    for i, scene in enumerate(scenes, 1):
        mp3 = AUDIO / f"scene_{i:02d}.mp3"
        wav = AUDIO / f"scene_{i:02d}.wav"
        subprocess.run(["edge-tts", "--voice", VOICE, "--text", scene["narration"], "--write-media", str(mp3)], check=True)
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "24000", "-ac", "1", "-sample_fmt", "s16", str(wav)], check=True)
        d = duration(wav)
        wavs.append(wav)
        start = cursor
        end = start + d
        timings.append({"index": i, "start": start, "end": end, "duration": d, **scene})

        parts = sentences(scene["narration"])
        total = sum(len(p) for p in parts)
        t = start
        for part in parts:
            d2 = d * len(part) / total
            captions.append((t, t + d2, part))
            t += d2

        cursor = end
        if i < len(scenes):
            gap = AUDIO / f"gap_{i:02d}.wav"
            silence(gap, GAP)
            wavs.append(gap)
            cursor += GAP

    concat(wavs, AUDIO / "narration.wav")

    srt = []
    for n, (start, end, text) in enumerate(captions, 1):
        srt.extend([str(n), f"{ts(start)} --> {ts(end)}", text, ""])
    (ROOT / "subtitles.srt").write_text("\n".join(srt))

    transcript = []
    for item in timings:
        transcript.extend([
            f"[{ts(item['start'])[:-4]}] {item['title']}",
            f"ON SCREEN: {item['action']}",
            item["narration"],
            "",
        ])
    (ROOT / "transcript.txt").write_text("\n".join(transcript))
    (ROOT / "timings.json").write_text(json.dumps({"total": cursor, "scenes": timings}, indent=2))
    print(f"narration: {cursor:.2f}s")
    print(f"scenes: {len(timings)}")
    print(f"captions: {len(captions)}")


if __name__ == "__main__":
    main()
