import json
import math
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
W, H = 1920, 1080
FPS = 30
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO = "/System/Library/Fonts/Supplemental/Courier New.ttf"

C_BG1, C_BG2 = (8, 12, 25), (17, 26, 50)
C_TEXT, C_MUTED = (235, 239, 250), (149, 164, 193)
C_CYAN, C_VIOLET = (56, 189, 248), (167, 139, 250)
C_GREEN, C_RED, C_AMBER = (52, 211, 153), (251, 113, 133), (251, 191, 36)
FONTS = {}


def f(size, bold=False, mono=False):
    key = (size, bold, mono)
    if key not in FONTS:
        FONTS[key] = ImageFont.truetype(FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG), size)
    return FONTS[key]


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def box(d, rect, fill, outline=None, width=2, radius=18):
    d.rounded_rectangle(rect, radius=radius, fill=fill, outline=outline, width=width)


def center(d, xy, text, fnt, fill=C_TEXT):
    d.text(xy, text, font=fnt, fill=fill, anchor="mm")


def wrap(d, text, fnt, max_width):
    lines, current = [], ""
    for word in text.split():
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


def make_base():
    img = Image.new("RGB", (W, H), C_BG1)
    px = img.load()
    for y in range(H):
        t = y / H
        c = tuple(int(C_BG1[i] * (1 - t) + C_BG2[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 80):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 7), width=1)
    for y in range(0, H, 80):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 7), width=1)
    return img


BASE = None


def header(d, scene, p, idx, total):
    a = int(255 * min(1, p * 4))
    d.text((70, 42), "GUARDRAIL COMMERCE OS  /  STELLAR HACKS: FULL ORBIT", font=f(19, True), fill=(*C_CYAN, a))
    d.text((70, 78), scene["title"], font=f(46, True), fill=(*C_TEXT, a))
    d.text((72, 136), scene["subtitle"], font=f(23), fill=(*C_MUTED, a))
    action = f"ON SCREEN: {scene['action']}"
    d.text((W - 70, 52), action, font=f(17), fill=(*C_AMBER, a), anchor="ra")
    box(d, (W - 720, 76, W - 70, 122), (251, 191, 36, 25), (*C_AMBER, 120), 1, 10)
    d.text((W - 90, 99), "LIVE TESTNET", font=f(16, True), fill=(*C_GREEN, a), anchor="ra")
    d.text((70, H - 42), f"{idx:02d} / {total}", font=f(17), fill=C_MUTED)
    x0, x1 = 170, W - 170
    d.line([(x0, H - 34), (x1, H - 34)], fill=(*C_MUTED, 80), width=3)
    d.line([(x0, H - 34), (x0 + (x1 - x0) * p, H - 34)], fill=C_CYAN, width=4)


def caption(d, text):
    if not text:
        return
    lines = wrap(d, text, f(27), 1500)
    h = 52 + len(lines) * 36
    y0 = H - h - 62
    box(d, (170, y0, W - 170, H - 62), (8, 12, 24, 225), (*C_MUTED, 100), 1, 16)
    for i, line in enumerate(lines):
        center(d, (W // 2, y0 + 32 + i * 36), line, f(27), C_TEXT)


def parse_srt(path):
    blocks = re.split(r"\n\s*\n", path.read_text().strip())
    out = []
    for block in blocks:
        lines = block.splitlines()
        if len(lines) < 3:
            continue
        a, b = lines[1].split(" --> ")

        def cv(v):
            h, m, rest = v.split(":")
            s, ms = rest.split(",")
            return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

        out.append((cv(a), cv(b), lines[2]))
    return out


def cursor(d, x, y, scale=1.0, color=C_TEXT):
    pts = [(x, y), (x, y + 34 * scale), (x + 9 * scale, y + 26 * scale), (x + 16 * scale, y + 40 * scale), (x + 24 * scale, y + 36 * scale), (x + 17 * scale, y + 22 * scale), (x + 29 * scale, y + 20 * scale)]
    d.polygon(pts, fill=color, outline=(10, 15, 30))


def typing(d, x, y, text, fnt, p, color=C_TEXT):
    count = int(len(text) * max(0, min(1, p)))
    d.text((x, y), text[:count], font=fnt, fill=color)


def wave(d, cx, cy, p, color=C_GREEN):
    for i in range(28):
        r = 8 + ((i * 9 + p * 120) % 120)
        alpha = int(180 * (1 - r / 140))
        d.arc((cx - r, cy - r, cx + r, cy + r), 200, 340, fill=(*color, alpha), width=3)


def screen(d, title):
    box(d, (120, 180, 1800, 940), (13, 20, 39, 245), (*C_MUTED, 120), 2, 24)
    d.rounded_rectangle((120, 180, 1800, 238), radius=24, fill=(24, 34, 61, 255))
    d.rectangle((120, 214, 1800, 238), fill=(24, 34, 61, 255))
    for i, color in enumerate([C_RED, C_AMBER, C_GREEN]):
        d.ellipse((154 + i * 28, 198, 170 + i * 28, 214), fill=color)
    d.text((270, 209), title, font=f(18, True), fill=C_MUTED, anchor="lm")
    return (160, 260, 1760, 900)


def node(d, cx, cy, label, color, r=62, alpha=255):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color, int(45 * alpha / 255)), outline=(*color, alpha), width=3)
    center(d, (cx, cy), label, f(18, True), C_TEXT)


def draw_1(d, p):
    cx, cy = W // 2, 500
    for i, color in enumerate([C_CYAN, C_VIOLET, C_GREEN, C_AMBER]):
        ang = -math.pi / 2 + i * math.pi / 2 + p * 0.8
        x, y = cx + math.cos(ang) * 380, cy + math.sin(ang) * 250
        node(d, x, y, ["OWNER", "GUARDRAIL", "AGENT", "MERCHANT"][i], color, 72)
        d.line([(cx, cy), (x, y)], fill=(*color, 90), width=3)
    r = 150 + math.sin(p * math.pi) * 12
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*C_CYAN, 35), outline=(*C_CYAN, 240), width=5)
    center(d, (cx, cy - 20), "GUARDRAIL", f(40, True))
    center(d, (cx, cy + 40), "COMMERCE OS", f(26, True), C_CYAN)
    center(d, (cx, 730), "Capped · quantum-verified · revocable", f(26), C_MUTED)


def draw_2(d, p):
    screen(d, "Guardrail Commerce OS — chat")
    box(d, (200, 300, 1200, 810), (18, 27, 52, 255), (*C_MUTED, 100), 1, 16)
    center(d, (700, 345), "Shopping agent", f(22, True), C_CYAN)
    box(d, (240, 390, 1120, 470), (28, 40, 72, 255), None, 0, 12)
    d.text((270, 420), "I only use catalog products and a shopper cap.", font=f(18), fill=C_TEXT)
    box(d, (240, 500, 1120, 610), (22, 78, 100, 255), None, 0, 12)
    typing(d, 270, 530, "Buy oracle feed under 0.5 USDC", f(23), (p - 0.35) * 2)
    box(d, (200, 840, 1200, 890), (16, 24, 46, 255), (*C_MUTED, 120), 1, 12)
    d.text((230, 862), "Type a request or speak…", font=f(17), fill=C_MUTED)
    box(d, (1240, 830, 1390, 900), (51, 65, 85, 255), None, 0, 14)
    center(d, (1315, 865), "Speak", f(19, True))
    wave(d, 1315, 865, p, C_GREEN) if p > 0.15 else None
    x = 200 + ease(min(1, p * 1.4)) * 1115
    cursor(d, x, 860 - ease(min(1, p * 1.4)) * 20, 1.2)


def draw_3(d, p):
    labels = [("MODEL", "product_ids + max_amount", C_CYAN, 150), ("HOST", "pricing + provenance + cart hash", C_VIOLET, 660), ("GUARDRAIL", "caps + PQ verify + revoke", C_GREEN, 1170)]
    for i, (label, detail, color, x) in enumerate(labels):
        t = ease((p - i * 0.15) * 2.2)
        xx = x + int((1 - t) * 100)
        box(d, (xx, 320, xx + 510, 560), (20, 30, 58, int(255 * t)), (*color, int(220 * t)), 3, 20)
        center(d, (xx + 255, 380), label, f(28, True), color)
        center(d, (xx + 255, 450), detail, f(19), C_TEXT)
        if i < 2:
            d.line([(xx + 510, 440), (xx + 650, 440)], fill=(*C_MUTED, 130), width=4)
    center(d, (W // 2, 680), "Money authority never enters the model", f(25), C_MUTED)


def draw_4(d, p):
    screen(d, "Catalog — host-owned truth")
    products = [("Reflector price feed", "0.10", C_CYAN), ("Contract risk scan", "0.20", C_VIOLET), ("DeFi route optimizer", "0.15", C_GREEN), ("Audit lite", "0.30", C_AMBER)]
    for i, (name, price, color) in enumerate(products):
        t = ease((p - i * 0.08) * 2)
        x = 200 + (i % 2) * 760
        y = 320 + (i // 2) * 250
        box(d, (x, y, x + 700, y + 210), (20, 30, 58, int(255 * t)), (*color, int(180 * t)), 2, 16)
        d.text((x + 28, y + 36), name, font=f(23, True), fill=C_TEXT)
        d.text((x + 28, y + 92), f"{price} credits", font=f(20), fill=color)
        d.text((x + 28, y + 140), "verified catalog item", font=f(16), fill=C_MUTED)
    if p > 0.45:
        d.rounded_rectangle((200, 320, 900, 530), radius=16, outline=(*C_CYAN, 220), width=5)
    cx = 200 + ease(min(1, (p - 0.4) * 2)) * 480
    cy = 320 + ease(min(1, (p - 0.4) * 2)) * 110
    cursor(d, cx, cy, 1.2)


def draw_5(d, p):
    chip_x = 220 + ease(min(1, p * 1.2)) * 620
    box(d, (chip_x, 400, chip_x + 380, 470), (56, 189, 248, 45), (*C_CYAN, 200), 2, 12)
    center(d, (chip_x + 190, 435), "oracle-feed", f(21, True))
    box(d, (1000, 360, 1160, 520), (167, 139, 250, 45), (*C_VIOLET, 200), 3, 14)
    center(d, (1080, 440), "PROVENANCE\nGATE", f(20, True), C_VIOLET)
    if p > 0.55:
        d.line([(1160, 440), (1320, 440)], fill=(*C_GREEN, 220), width=5)
        center(d, (1420, 405), "cart hash", f(19, True), C_GREEN)
        center(d, (1420, 460), "9f2c…8a41", f(20, mono=True), C_TEXT)


def draw_6(d, p):
    center(d, (W // 2, 350), "Cart total", f(26), C_MUTED)
    center(d, (W // 2, 430), "0.10 credits", f(58, True), C_TEXT)
    center(d, (W // 2, 500), "Shopper cap: 0.50 credits", f(24), C_MUTED)
    x0, x1 = 460, 1460
    d.line([(x0, 590), (x1, 590)], fill=(*C_MUTED, 90), width=18)
    d.rounded_rectangle((x0, 581, x1, 599), radius=9, fill=(*C_MUTED, 60))
    d.line([(x0, 590), (x0 + int((x1 - x0) * 0.2 * ease(p * 1.5)), 590)], fill=C_GREEN, width=18)
    center(d, (W // 2, 650), "20% of authorized budget", f(22), C_GREEN)
    if p > 0.6:
        d.ellipse((930, 710, 1010, 790), outline=(*C_GREEN, 230), width=6)
        d.line([(955, 750), (975, 770), (1010, 725)], fill=C_GREEN, width=10)


def draw_7(d, p):
    fields = ["agent", "merchant", "amount", "reference", "expiry", "contract id"]
    for i, field in enumerate(fields):
        y = 290 + i * 78
        box(d, (180, y, 620, y + 58), (20, 30, 58, 240), (*C_MUTED, 100), 1, 10)
        d.text((210, y + 29), field, font=f(19), fill=C_TEXT, anchor="lm")
        x = 620 + int(ease((p * 2 + i * 0.1) % 1) * 420)
        d.ellipse((x, y + 23, x + 12, y + 35), fill=C_CYAN)
    box(d, (1100, 290, 1700, 740), (20, 30, 58, 245), (*C_VIOLET, 200), 3, 20)
    center(d, (1400, 360), "intent_hash", f(34, True), C_VIOLET)
    center(d, (1400, 430), "SHA-256", f(22), C_MUTED)
    digest = "8cdb69263e3ed5e149ee472507a8d7fa7850d26bbed465affc107fb73f98bba9"
    center(d, (1400, 520), digest[:20], f(21, mono=True), C_TEXT)
    center(d, (1400, 570), digest[20:40], f(21, mono=True), C_TEXT)
    center(d, (1400, 620), digest[40:], f(21, mono=True), C_TEXT)


def draw_8(d, p):
    for i in range(26):
        x = 180 + (i * 86 + int(p * 160)) % 1560
        y = 300 + (i * 61) % 420
        d.line([(x, y), (x + 60, y + 60)], fill=(*C_VIOLET, 55), width=2)
        d.ellipse((x, y, x + 7, y + 7), fill=(*C_CYAN, 140))
    box(d, (560, 320, 1360, 620), (20, 30, 58, 245), (*C_VIOLET, 220), 4, 24)
    center(d, (960, 410), "ML-DSA-65", f(62, True))
    center(d, (960, 485), "FIPS 204 · Protocol 30", f(25), C_VIOLET)
    box(d, (760, 540, 1160, 590), (52, 211, 153, 45), (*C_GREEN, 180), 2, 12)
    center(d, (960, 565), "SIGNATURE VERIFIED", f(19, True), C_GREEN)
    if p > 0.55:
        t = ease((p - 0.55) * 2.2)
        r = int(70 * t)
        d.ellipse((1450 - r, 470 - r, 1450 + r, 470 + r), outline=(*C_GREEN, 240), width=8)
        d.line([(1415, 470), (1440, 495), (1495, 435)], fill=C_GREEN, width=12)


def draw_9(d, p):
    screen(d, "Soroban testnet — authorize_payment_pq")
    box(d, (260, 340, 820, 620), (20, 30, 58, 245), (*C_GREEN, 180), 3, 18)
    center(d, (540, 410), "GuardrailPolicy", f(30, True))
    center(d, (540, 480), "caps · allowlist · expiry", f(21), C_MUTED)
    center(d, (540, 550), "ml_dsa_65_verify → OK", f(23, True), C_GREEN)
    box(d, (900, 340, 1660, 620), (12, 25, 28, 245), (*C_GREEN, 150), 2, 18)
    center(d, (1280, 390), "POLICY TX", f(19, True), C_GREEN)
    center(d, (1280, 460), "5609473715…6fed70", f(25, mono=True))
    center(d, (1280, 530), "stellar.expert/explorer/testnet", f(18), C_MUTED)
    cursor(d, 900 + ease(min(1, p * 1.5)) * 500, 500, 1.1)


def draw_10(d, p):
    center(d, (W // 2, 340), "Testnet settlement", f(34, True))
    node(d, 420, 540, "AGENT WALLET", C_CYAN, 82)
    node(d, 1500, 540, "MERCHANT", C_GREEN, 82)
    d.line([(502, 540), (1418, 540)], fill=(*C_MUTED, 120), width=6)
    x = int(502 + ease(min(1, p * 1.1)) * 916)
    d.ellipse((x - 28, 512, x + 28, 568), fill=C_AMBER)
    center(d, (x, 540), "XLM", f(15, True), (20, 25, 40))
    center(d, (W // 2, 690), "Payment tx  25029d397…50843d", f(24, mono=True), C_TEXT)
    center(d, (W // 2, 750), "No credentials in the model", f(22), C_MUTED)


def draw_11(d, p):
    screen(d, "Purchase receipt — ord_mxr6slpp")
    rows = [
        ("CART HASH", "9f2c…8a41", C_CYAN),
        ("INTENT HASH", "8cdb69…bba9", C_VIOLET),
        ("PQ VERIFICATION", "ML-DSA-65 verified", C_GREEN),
        ("POLICY TX", "56094737…6fed70", C_GREEN),
        ("SETTLEMENT TX", "25029d39…50843d", C_AMBER),
    ]
    for i, (label, value, color) in enumerate(rows):
        t = ease((p - 0.1 - i * 0.12) * 2.5)
        if t <= 0:
            continue
        y = 320 + i * 100
        box(d, (260, y, 1660, y + 80), (20, 30, 58, int(255 * t)), (*color, int(160 * t)), 2, 12)
        d.text((300, y + 40), label, font=f(19, True), fill=color, anchor="lm")
        d.text((760, y + 40), value, font=f(20, mono=True), fill=C_TEXT, anchor="lm")
    cy = 320 + ease(min(1, p * 1.3)) * 480
    cursor(d, 1500, cy, 1.1)


def draw_12(d, p):
    screen(d, "Cap rejection — host boundary")
    box(d, (220, 320, 1300, 420), (22, 78, 100, 255), None, 0, 12)
    typing(d, 260, 370, "Buy audit lite under 0.1 USDC", f(25), (p - 0.2) * 2)
    if p > 0.55:
        t = ease((p - 0.55) * 2.5)
        box(d, (260, 520 + int((1 - t) * 40), 1660, 650 + int((1 - t) * 40)), (251, 113, 133, 45), (*C_RED, 230), 4, 16)
        center(d, (960, 585 + int((1 - t) * 40)), "REJECTED: over_authorized_cap", f(30, True), C_RED)
        center(d, (960, 720), "No policy authority was created", f(23), C_MUTED)


def draw_13(d, p):
    center(d, (W // 2, 330), "On-chain policy rejection", f(36, True))
    x = int(260 + ease(min(1, p * 1.2)) * 720)
    box(d, (x, 450, x + 420, 550), (56, 189, 248, 40), (*C_CYAN, 200), 3, 14)
    center(d, (x + 210, 500), "CART 0.30", f(24, True))
    box(d, (1180, 420, 1340, 600), (251, 113, 133, 50), (*C_RED, 230), 4, 16)
    center(d, (1260, 510), "PER-CALL\nCAP", f(23, True), C_RED)
    if p > 0.55:
        center(d, (W // 2, 700), "Error(Contract, #7) · simulation failed", f(27, True), C_RED)
        center(d, (W // 2, 760), "No transaction submitted", f(23), C_MUTED)
        d.line([(1160, 470), (1260, 570)], fill=C_RED, width=10)
        d.line([(1260, 470), (1160, 570)], fill=C_RED, width=10)


def draw_14(d, p):
    box(d, (220, 330, 640, 450), (251, 113, 133, 50), (*C_RED, 230), 4, 18)
    center(d, (430, 390), "OWNER: REVOKE", f(27, True))
    pressed = ease(max(0, (p - 0.35) * 2.5))
    d.line([(640, 390), (1260, 390)], fill=(*C_RED, int(240 * pressed)), width=6)
    node(d, 1450, 390, "AGENT", C_RED if pressed < 0.5 else C_MUTED, 86, int(255 - 120 * pressed))
    if pressed > 0.5:
        d.line([(1400, 340), (1500, 440)], fill=C_RED, width=12)
        d.line([(1500, 340), (1400, 440)], fill=C_RED, width=12)
        center(d, (1450, 560), "Error #4 · revoked", f(22, True), C_RED)
    center(d, (W // 2, 760), "Capped · quantum-verified · revocable", f(36, True))
    center(d, (W // 2, 830), "Guardrail · Stellar testnet · Protocol 30 + ML-DSA-65", f(22), C_MUTED)


SCENES = [draw_1, draw_2, draw_3, draw_4, draw_5, draw_6, draw_7, draw_8, draw_9, draw_10, draw_11, draw_12, draw_13, draw_14]


def caption_at(captions, t):
    for a, b, text in captions:
        if a <= t <= b:
            return text
    return None


def main():
    global BASE
    BASE = make_base()
    data = json.loads((ROOT / "timings.json").read_text())
    scenes, total = data["scenes"], data["total"]
    captions = parse_srt(ROOT / "subtitles.srt")
    output = ROOT / "Guardrail-Commerce-Demo-silent.mp4"
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(output)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames = int(total * FPS)
    for n in range(frames):
        t = n / FPS
        current, lp, idx = scenes[-1], 1.0, len(scenes)
        for item in scenes:
            if item["start"] <= t <= item["end"]:
                current, idx = item, item["index"]
                lp = (t - item["start"]) / max(0.001, item["end"] - item["start"])
                break
        img = BASE.copy()
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")
        header(d, current, lp, idx, len(scenes))
        SCENES[idx - 1](d, lp)
        caption(d, caption_at(captions, t))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    print(f"silent: {output}")
    print(f"frames: {frames}")


if __name__ == "__main__":
    main()
