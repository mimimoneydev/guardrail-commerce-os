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
GAP = 0.35


def read_wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def make_silence(path: Path, seconds: float, rate: int = 24000) -> None:
    frames = int(rate * seconds)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"\x00\x00" * frames)


def concat_wavs(paths, output: Path) -> None:
    with wave.open(str(paths[0]), "rb") as first:
        params = first.getparams()
    with wave.open(str(output), "wb") as out:
        out.setparams(params)
        for path in paths:
            with wave.open(str(path), "rb") as wf:
                out.writeframes(wf.readframes(wf.getnframes()))


def split_sentences(text: str):
    parts = []
    current = ""
    for word in text.split():
        current += (" " if current else "") + word
        if word.endswith((".", "!", "?")) and len(current) > 25:
            parts.append(current)
            current = ""
    if current:
        parts.append(current)
    return parts


def fmt_ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    scenes = json.loads((ROOT / "scenes.json").read_text())
    wavs = []
    timings = []
    captions = []
    cursor = 0.0

    for i, scene in enumerate(scenes, 1):
        mp3 = AUDIO / f"scene_{i:02d}.mp3"
        wav = AUDIO / f"scene_{i:02d}.wav"
        subprocess.run(
            ["edge-tts", "--voice", VOICE, "--text", scene["narration"], "--write-media", str(mp3)],
            check=True,
        )
        subprocess.run(
            [FFMPEG, "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "24000", "-ac", "1", "-sample_fmt", "s16", str(wav)],
            check=True,
        )
        duration = read_wav_duration(wav)
        wavs.append(wav)
        start = cursor
        end = start + duration
        timings.append({"index": i, "start": start, "end": end, "duration": duration, **scene})

        sentences = split_sentences(scene["narration"])
        total_chars = sum(len(s) for s in sentences)
        t = start
        for sentence in sentences:
            share = len(sentence) / total_chars
            caption_duration = duration * share
            captions.append((t, t + caption_duration, sentence))
            t += caption_duration

        cursor = end
        if i < len(scenes):
            silence = AUDIO / f"gap_{i:02d}.wav"
            make_silence(silence, GAP)
            wavs.append(silence)
            cursor += GAP

    combined = AUDIO / "narration.wav"
    concat_wavs(wavs, combined)

    srt_lines = []
    for n, (start, end, text) in enumerate(captions, 1):
        srt_lines.extend([str(n), f"{fmt_ts(start)} --> {fmt_ts(end)}", text, ""])
    (ROOT / "subtitles.srt").write_text("\n".join(srt_lines))

    transcript = []
    for item in timings:
        transcript.extend([f"[{fmt_ts(item['start'])[:-4]}] {item['title']}", item["narration"], ""])
    (ROOT / "transcript.txt").write_text("\n".join(transcript))
    (ROOT / "timings.json").write_text(json.dumps({"total": cursor, "scenes": timings}, indent=2))

    print(f"narration: {cursor:.2f}s")
    print(f"scenes: {len(timings)}")
    print(f"captions: {len(captions)}")


if __name__ == "__main__":
    main()
