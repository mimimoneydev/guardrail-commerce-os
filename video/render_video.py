import json
import math
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
W, H = 1280, 720
FPS = 30
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO = "/System/Library/Fonts/Supplemental/Courier New.ttf"

C_BG1 = (9, 13, 27)
C_BG2 = (18, 27, 52)
C_TEXT = (232, 236, 248)
C_MUTED = (147, 161, 187)
C_CYAN = (56, 189, 248)
C_VIOLET = (167, 139, 250)
C_GREEN = (52, 211, 153)
C_RED = (251, 113, 133)
C_AMBER = (251, 191, 36)


def font(size, bold=False, mono=False):
    path = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    return ImageFont.truetype(path, size)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def parse_srt(path):
    text = path.read_text()
    blocks = re.split(r"\n\s*\n", text.strip())
    out = []
    for block in blocks:
        lines = block.splitlines()
        if len(lines) < 3:
            continue
        times = lines[1].split(" --> ")

        def ts(value):
            h, m, rest = value.split(":")
            s, ms = rest.split(",")
            return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

        out.append((ts(times[0]), ts(times[1]), lines[2]))
    return out


def make_base():
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        t = y / H
        r = int(C_BG1[0] * (1 - t) + C_BG2[0] * t)
        g = int(C_BG1[1] * (1 - t) + C_BG2[1] * t)
        b = int(C_BG1[2] * (1 - t) + C_BG2[2] * t)
        for x in range(W):
            px[x, y] = (r, g, b)
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 64):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 8), width=1)
    for y in range(0, H, 64):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 8), width=1)
    return img


BASE = None
FONTS = {}


def f(size, bold=False, mono=False):
    key = (size, bold, mono)
    if key not in FONTS:
        FONTS[key] = font(size, bold, mono)
    return FONTS[key]


def alpha_box(d, box, fill, outline=None, width=1, radius=14):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def centered(d, xy, text, fnt, fill=C_TEXT):
    d.text(xy, text, font=fnt, fill=fill, anchor="mm")


def wrap(d, text, fnt, max_width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if d.textlength(trial, font=fnt) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines[:2]


def draw_header(d, title, subtitle, p):
    a = int(255 * min(1, p * 4))
    d.text((48, 34), "GUARDRAIL  /  STELLAR HACKS: FULL ORBIT", font=f(15, True), fill=(*C_CYAN, a))
    d.text((48, 66), title, font=f(38, True), fill=(*C_TEXT, a))
    d.text((50, 112), subtitle, font=f(18), fill=(*C_MUTED, a))


def draw_caption(d, caption, t):
    if not caption:
        return
    lines = wrap(d, caption, f(23), 1060)
    height = 42 + len(lines) * 30
    y0 = H - height - 28
    alpha_box(d, (100, y0, W - 100, H - 28), (8, 12, 24, 220), (*C_MUTED, 90), 1, 12)
    for i, line in enumerate(lines):
        centered(d, (W // 2, y0 + 28 + i * 30), line, f(23), C_TEXT)


def draw_footer(d, idx, total, p):
    d.text((48, H - 34), f"{idx:02d} / {total}", font=f(13), fill=C_MUTED)
    x0, x1 = 120, W - 120
    d.line([(x0, H - 27), (x1, H - 27)], fill=(*C_MUTED, 80), width=2)
    d.line([(x0, H - 27), (x0 + (x1 - x0) * p, H - 27)], fill=C_CYAN, width=3)


def node(d, cx, cy, label, color, scale=1.0):
    r = int(38 * scale)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, 45), outline=(*color, 220), width=2)
    centered(d, (cx, cy), label, f(13, True), C_TEXT)


def scene_1(d, p):
    cx, cy = W // 2, 330
    for i, color in enumerate([C_CYAN, C_VIOLET, C_GREEN, C_AMBER]):
        ang = -math.pi / 2 + i * math.pi / 2 + p * 0.5
        x = cx + math.cos(ang) * 250
        y = cy + math.sin(ang) * 160
        node(d, x, y, ["OWNER", "POLICY", "AGENT", "STELLAR"][i], color, 0.85)
        d.line([(cx, cy), (x, y)], fill=(*color, 90), width=2)
    r = 86 + math.sin(p * math.pi) * 6
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*C_CYAN, 35), outline=(*C_CYAN, 230), width=3)
    centered(d, (cx, cy), "G", f(58, True), C_TEXT)
    centered(d, (W // 2, 500), "Capped · quantum-verified · revocable", f(22), C_MUTED)


def scene_2(d, p):
    x, y = W // 2, 360
    alpha_box(d, (x - 220, y - 120, x + 220, y + 120), (20, 30, 56, 235), (*C_MUTED, 120), 2, 20)
    d.text((x, y - 80), "AGENT WALLET", font=f(22, True), fill=C_TEXT, anchor="mm")
    for i in range(3):
        dy = int((p * 220 + i * 60) % 220)
        d.ellipse((x - 150 + i * 150, y + 10 + dy, x - 130 + i * 150, y + 30 + dy), fill=C_RED)
    alpha_box(d, (760, 250, 1120, 330), (251, 113, 133, 35), (*C_RED, 160), 1, 12)
    centered(d, (940, 290), "leaked key  /  bad prompt", f(18, True), C_TEXT)
    alpha_box(d, (160, 430, 560, 510), (56, 189, 248, 35), (*C_CYAN, 160), 1, 12)
    centered(d, (360, 470), "Ed25519 transaction signature", f(17), C_TEXT)
    alpha_box(d, (720, 430, 1120, 510), (167, 139, 250, 35), (*C_VIOLET, 180), 1, 12)
    centered(d, (920, 470), "+ Soroban policy layer", f(17, True), C_TEXT)


def scene_3(d, p):
    cards = [
        ("DAILY CAP", "5 USDC", C_CYAN),
        ("PER-CALL CAP", "2 USDC", C_VIOLET),
        ("MERCHANT", "allowlisted", C_GREEN),
        ("EXPIRY", "10 days", C_AMBER),
    ]
    for i, (label, value, color) in enumerate(cards):
        t = ease((p - i * 0.12) * 2.2)
        x = int(120 + i * 270 + (1 - t) * 80)
        y = 280
        alpha = int(255 * t)
        alpha_box(d, (x, y, x + 230, y + 190), (20, 30, 56, alpha), (*color, alpha), 2, 16)
        d.text((x + 20, y + 30), label, font=f(15, True), fill=(*color, alpha))
        d.text((x + 20, y + 82), value, font=f(30, True), fill=(*C_TEXT, alpha))
    centered(d, (W // 2, 560), "Owner sets the rules before the agent ever spends", f(20), C_MUTED)


def scene_4(d, p):
    fields = ["agent", "merchant", "amount", "reference", "expiry", "contract id"]
    for i, field in enumerate(fields):
        y = 250 + i * 52
        alpha_box(d, (110, y, 430, y + 42), (20, 30, 56, 230), (*C_MUTED, 100), 1, 10)
        d.text((130, y + 21), field, font=f(17), fill=C_TEXT, anchor="lm")
        x = int(430 + (p * 300 + i * 30) % 300)
        d.ellipse((x, y + 15, x + 12, y + 27), fill=C_CYAN)
        d.line([(x + 12, y + 21), (760, y + 21)], fill=(*C_CYAN, 60), width=1)
    alpha_box(d, (770, 250, 1160, 490), (20, 30, 56, 240), (*C_VIOLET, 180), 2, 18)
    d.text((965, 300), "SHA-256", font=f(19, True), fill=C_VIOLET, anchor="mm")
    d.text((965, 350), "intent_hash", font=f(32, True), fill=C_TEXT, anchor="mm")
    d.text((965, 410), "8cdb69…f98bba9", font=f(17, mono=True), fill=C_MUTED, anchor="mm")


def scene_5(d, p):
    for i in range(14):
        x = 160 + (i * 70 + int(p * 120)) % 980
        y = 230 + (i * 47) % 260
        d.line([(x, y), (x + 40, y + 40)], fill=(*C_VIOLET, 45), width=1)
        d.ellipse((x, y, x + 5, y + 5), fill=(*C_CYAN, 120))
    alpha_box(d, (390, 250, 890, 470), (20, 30, 56, 240), (*C_VIOLET, 200), 2, 22)
    centered(d, (640, 315), "ML-DSA-65", f(52, True), C_TEXT)
    centered(d, (640, 375), "FIPS 204 · Protocol 30", f(20), C_VIOLET)
    alpha_box(d, (520, 420, 760, 460), (52, 211, 153, 40), (*C_GREEN, 170), 1, 10)
    centered(d, (640, 440), "SIGNATURE VERIFIED ON-CHAIN", f(14, True), C_GREEN)
    if p > 0.5:
        d.ellipse((930, 300, 1030, 400), outline=(*C_GREEN, 220), width=4)
        d.line([(958, 350), (980, 372), (1010, 330)], fill=C_GREEN, width=8)


def scene_6(d, p):
    labels = [("PQ VERIFY", C_VIOLET), ("POLICY CHECK", C_CYAN), ("x402", C_AMBER), ("USDC PAID", C_GREEN)]
    for i, (label, color) in enumerate(labels):
        x = 110 + i * 280
        alpha_box(d, (x, 300, x + 220, 390), (20, 30, 56, 235), (*color, 180), 2, 14)
        centered(d, (x + 110, 345), label, f(17, True), C_TEXT)
        if i < 3:
            d.line([(x + 220, 345), (x + 280, 345)], fill=(*C_MUTED, 120), width=2)
    px = int(110 + (p * 3.2 % 4) * 280)
    d.ellipse((px + 95, 335, px + 125, 365), fill=C_AMBER)
    centered(d, (W // 2, 500), "Payment only happens after the policy says yes", f(21), C_MUTED)


def scene_7(d, p):
    alpha_box(d, (110, 220, 1170, 560), (15, 23, 44, 240), (*C_MUTED, 100), 1, 18)
    d.text((150, 260), "Guardrail dashboard", font=f(24, True), fill=C_TEXT)
    items = [("DAILY CAP", "5.00 USDC", C_CYAN), ("SPENT", "1.00 USDC", C_GREEN), ("STATUS", "ACTIVE", C_VIOLET)]
    for i, (label, value, color) in enumerate(items):
        x = 150 + i * 320
        alpha_box(d, (x, 310, x + 280, 400), (25, 36, 66, 240), (*color, 130), 1, 12)
        d.text((x + 18, 330), label, font=f(13, True), fill=color)
        d.text((x + 18, 355), value, font=f(24, True), fill=C_TEXT)
    d.line([(150, 445), (1130, 445)], fill=(*C_MUTED, 80), width=8)
    d.line([(150, 445), (150 + int(980 * min(1, p * 1.5)), 445)], fill=C_CYAN, width=8)
    for i in range(3):
        t = ease((p - 0.25 - i * 0.18) * 3)
        if t <= 0:
            continue
        y = 480 + i * 32
        d.ellipse((150, y, 162, y + 12), fill=C_GREEN)
        d.text((180, y), ["pq_auth · 0.10 USDC · tx 799581b3…", "event emitted · contract CCLXX…", "explorer link verified"][i], font=f(14), fill=C_TEXT)


def scene_8(d, p):
    x = int(200 + min(1, p * 1.4) * 420)
    alpha_box(d, (100, 300, x + 170, 390), (56, 189, 248, 35), (*C_CYAN, 180), 2, 12)
    centered(d, (x + 135, 345), "AGENT REQUEST", f(16, True), C_TEXT)
    alpha_box(d, (760, 260, 900, 430), (251, 113, 133, 40), (*C_RED, 220), 3, 14)
    centered(d, (830, 345), "DAILY\nCAP", f(20, True), C_RED)
    for i in range(3):
        d.line([(x + 170, 320 + i * 25), (740, 320 + i * 25)], fill=(*C_RED, 70), width=2)
    alpha_box(d, (930, 300, 1180, 390), (251, 113, 133, 35), (*C_RED, 180), 1, 12)
    centered(d, (1055, 345), "Error #8", f(24, True), C_RED)
    centered(d, (W // 2, 500), "Rejected during simulation — no transaction submitted", f(20), C_MUTED)


def scene_9(d, p):
    alpha_box(d, (140, 300, 460, 400), (251, 113, 133, 45), (*C_RED, 220), 3, 16)
    centered(d, (300, 350), "OWNER: REVOKE", f(22, True), C_TEXT)
    pressed = ease(max(0, (p - 0.35) * 3))
    d.line([(480, 350), (760, 350)], fill=(*C_RED, int(220 * pressed)), width=4)
    node(d, 900, 350, "AGENT", C_RED if pressed < 0.5 else C_MUTED, 1.1)
    if pressed > 0.5:
        d.line([(860, 310), (940, 390)], fill=C_RED, width=8)
        d.line([(940, 310), (860, 390)], fill=C_RED, width=8)
        alpha_box(d, (780, 430, 1020, 480), (251, 113, 133, 35), (*C_RED, 180), 1, 10)
        centered(d, (900, 455), "Error #4 · revoked", f(15, True), C_RED)
    centered(d, (W // 2, 540), "Capped · quantum-verified · revocable", f(26, True), C_TEXT)


SCENES = [scene_1, scene_2, scene_3, scene_4, scene_5, scene_6, scene_7, scene_8, scene_9]


def caption_at(captions, t):
    for start, end, text in captions:
        if start <= t <= end:
            return text
    return None


def main():
    global BASE
    BASE = make_base()
    data = json.loads((ROOT / "timings.json").read_text())
    scenes = data["scenes"]
    total = data["total"]
    captions = parse_srt(ROOT / "subtitles.srt")
    out_video = ROOT / "guardrail-demo-silent.mp4"

    cmd = [
        FFMPEG, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(out_video),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames = int(total * FPS)
    for n in range(frames):
        t = n / FPS
        scene = None
        local_p = 0.0
        idx = 0
        for item in scenes:
            if item["start"] <= t <= item["end"]:
                scene = item
                idx = item["index"]
                local_p = (t - item["start"]) / max(0.001, item["end"] - item["start"])
                break
        if scene is None:
            scene = scenes[-1]
            idx = len(scenes)
            local_p = 1.0

        img = BASE.copy()
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")
        draw_header(d, scene["title"], scene["subtitle"], local_p)
        SCENES[idx - 1](d, local_p)
        draw_caption(d, caption_at(captions, t), t)
        draw_footer(d, idx, len(scenes), (t / total))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    print(f"silent video: {out_video}")
    print(f"frames: {frames}")


if __name__ == "__main__":
    main()
