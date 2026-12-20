from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

BG = "#0B1020"
PANEL = "#121A30"
TEXT = "#E8ECF8"
MUTED = "#9AA8C7"
CYAN = "#38BDF8"
VIOLET = "#A78BFA"
GREEN = "#34D399"
AMBER = "#FBBF24"
RED = "#FB7185"
FONT = "Arial, Helvetica, sans-serif"


def svg_open(w, h, title, subtitle):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#080C19"/><stop offset="1" stop-color="#131D36"/></linearGradient>
  <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#8FA3C7"/></marker>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" fill="none" stroke="#FFFFFF" stroke-opacity="0.04" stroke-width="1"/></pattern>
  <filter id="soft"><feGaussianBlur stdDeviation="10" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<rect width="{w}" height="{h}" fill="url(#bg)"/><rect width="{w}" height="{h}" fill="url(#grid)"/>
<text x="48" y="58" font-family="{FONT}" font-size="30" font-weight="700" fill="{TEXT}">{title}</text>
<text x="48" y="88" font-family="{FONT}" font-size="15" fill="{MUTED}">{subtitle}</text>
'''


def box(x, y, w, h, title, lines, color, subtitle=None):
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{PANEL}" stroke="{color}" stroke-opacity="0.75" stroke-width="2"/>']
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="6" rx="3" fill="{color}"/>')
    ty = y + 36
    out.append(f'<text x="{x+20}" y="{ty}" font-family="{FONT}" font-size="17" font-weight="700" fill="{color}">{title}</text>')
    if subtitle:
        out.append(f'<text x="{x+20}" y="{ty+22}" font-family="{FONT}" font-size="12" fill="{MUTED}">{subtitle}</text>')
        ty += 24
    for i, line in enumerate(lines):
        out.append(f'<text x="{x+20}" y="{ty+26+i*19}" font-family="{FONT}" font-size="13" fill="{TEXT}">{line}</text>')
    return "\n".join(out)


def arrow(x1, y1, x2, y2, color="#8FA3C7", label=None, lx=None, ly=None):
    out = [f'<path d="M {x1} {y1} L {x2} {y2}" fill="none" stroke="{color}" stroke-opacity="0.8" stroke-width="2.2" marker-end="url(#arrow)"/>']
    if label:
        out.append(f'<rect x="{lx or (x1+x2)/2-50}" y="{ly or (y1+y2)/2-18}" width="100" height="22" rx="6" fill="#0B1020" stroke="{color}" stroke-opacity="0.45"/>')
        out.append(f'<text x="{(lx or (x1+x2)/2-50)+50}" y="{(ly or (y1+y2)/2-18)+15}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{MUTED}">{label}</text>')
    return "\n".join(out)


def banner():
    w, h = 1600, 420
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>
  <linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070B17"/><stop offset="0.55" stop-color="#101A33"/><stop offset="1" stop-color="#172554"/></linearGradient>
  <radialGradient id="glow" cx="0.25" cy="0.4" r="0.55"><stop offset="0" stop-color="#38BDF8" stop-opacity="0.28"/><stop offset="1" stop-color="#38BDF8" stop-opacity="0"/></radialGradient>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" fill="none" stroke="#FFFFFF" stroke-opacity="0.05" stroke-width="1"/></pattern>
</defs>
<rect width="{w}" height="{h}" fill="url(#b)"/><rect width="{w}" height="{h}" fill="url(#glow)"/><rect width="{w}" height="{h}" fill="url(#grid)"/>
<g transform="translate(86,104)">
  <path d="M70 0 L128 22 V78 C128 118 102 146 70 162 C38 146 12 118 12 78 V22 Z" fill="#0E1A34" stroke="{CYAN}" stroke-width="4"/>
  <path d="M70 24 L106 38 V78 C106 105 90 124 70 136 C50 124 34 105 34 78 V38 Z" fill="none" stroke="{VIOLET}" stroke-width="2" stroke-opacity="0.8"/>
  <text x="70" y="96" text-anchor="middle" font-family="{FONT}" font-size="54" font-weight="700" fill="{TEXT}">G</text>
</g>
<text x="258" y="190" font-family="{FONT}" font-size="76" font-weight="700" fill="{TEXT}" letter-spacing="2">GUARDRAIL</text>
<text x="262" y="246" font-family="{FONT}" font-size="34" font-weight="700" fill="{CYAN}" letter-spacing="3">COMMERCE OS</text>
<text x="264" y="298" font-family="{FONT}" font-size="21" fill="{MUTED}">Capped · quantum-verified · revocable agent spend on Stellar</text>
<g font-family="{FONT}" font-size="14" font-weight="700">
  <rect x="264" y="330" width="210" height="34" rx="17" fill="#1D2B4D" stroke="{VIOLET}" stroke-opacity="0.7"/><text x="369" y="352" text-anchor="middle" fill="#C4B5FD">ML-DSA-65 · FIPS 204</text>
  <rect x="488" y="330" width="210" height="34" rx="17" fill="#0C3B2E" stroke="{GREEN}" stroke-opacity="0.7"/><text x="593" y="352" text-anchor="middle" fill="#6EE7B7">Stellar Protocol 30</text>
  <rect x="712" y="330" width="150" height="34" rx="17" fill="#3A2A10" stroke="{AMBER}" stroke-opacity="0.7"/><text x="787" y="352" text-anchor="middle" fill="#FCD34D">x402 + Wallet</text>
</g>
<g transform="translate(1120,96)" font-family="{FONT}">
  <text x="0" y="0" font-size="13" fill="{MUTED}" letter-spacing="2">LIVE FLOW</text>
  <rect x="0" y="26" width="390" height="64" rx="12" fill="#121A30" stroke="{CYAN}" stroke-opacity="0.45"/><text x="18" y="53" font-size="15" font-weight="700" fill="{TEXT}">Shopper intent</text><text x="18" y="74" font-size="12" fill="{MUTED}">voice or text · product IDs + max amount</text>
  <rect x="0" y="110" width="390" height="64" rx="12" fill="#121A30" stroke="{VIOLET}" stroke-opacity="0.55"/><text x="18" y="137" font-size="15" font-weight="700" fill="{TEXT}">ML-DSA-65 intent signature</text><text x="18" y="158" font-size="12" fill="{MUTED}">bound on-chain to agent, merchant, amount, expiry</text>
  <rect x="0" y="194" width="390" height="64" rx="12" fill="#121A30" stroke="{GREEN}" stroke-opacity="0.55"/><text x="18" y="221" font-size="15" font-weight="700" fill="{TEXT}">GuardrailPolicy + receipt</text><text x="18" y="242" font-size="12" fill="{MUTED}">caps · allowlist · revoke · real testnet tx hashes</text>
</g>
</svg>'''
    (OUT / "banner.svg").write_text(svg)


def logo():
    (OUT / "logo.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 180 180">
<rect width="180" height="180" rx="34" fill="#0B1020"/>
<path d="M90 22 L148 44 V92 C148 128 122 152 90 164 C58 152 32 128 32 92 V44 Z" fill="#101A33" stroke="{CYAN}" stroke-width="4"/>
<path d="M90 46 L124 59 V92 C124 116 109 132 90 142 C71 132 56 116 56 92 V59 Z" fill="none" stroke="{VIOLET}" stroke-width="2"/>
<text x="90" y="116" text-anchor="middle" font-family="{FONT}" font-size="62" font-weight="700" fill="{TEXT}">G</text>
</svg>''')


def architecture_svg():
    w, h = 1400, 920
    svg = [svg_open(w, h, "System Architecture", "Guardrail Commerce OS · trust boundaries, wallet authority and Stellar settlement")]
    svg.append(box(70, 150, 420, 100, "Shopper / Voice UI", ["voice or text intent", "max_amount only"], CYAN))
    svg.append(box(70, 320, 420, 170, "Commerce OS Host", ["catalog truth · host pricing", "provenance gate · cart hash", "optional LLM planner boundary", "receipt + order store"], VIOLET, "the model never sees prices or credentials"))
    svg.append(box(70, 560, 420, 130, "Agent CLI + Planner", ["product_ids + max_amount", "intent_hash lookup", "authorize_payment_pq"], CYAN))
    svg.append(box(70, 750, 420, 100, "ML-DSA-65 Signer", ["FIPS 204 · context guardrail-v1", "local secret key"], VIOLET))
    svg.append(box(900, 150, 430, 100, "Owner Dashboard", ["policy status · timeline", "one-click revoke"], AMBER))
    svg.append(box(900, 320, 430, 190, "GuardrailPolicy Contract", ["per-call cap · daily cap · rollover", "merchant allowlist · expiry · pause", "revoke kill switch", "ml_dsa_65_verify on-chain"], GREEN, "Soroban · Stellar testnet"))
    svg.append(box(900, 570, 430, 100, "Settlement Rail", ["demo-native-xlm · real testnet XLM", "optional x402/USDC with facilitator"], AMBER))
    svg.append(box(900, 740, 430, 120, "Guardrail API / Event Feed", ["events · explorer links", "x402 paid resource (optional)"], GREEN))

    svg.append(arrow(280, 250, 280, 320, CYAN, "intent", 180, 262))
    svg.append(arrow(280, 490, 280, 560, CYAN, "product_ids + max_amount", 150, 508))
    svg.append(arrow(280, 690, 280, 750, VIOLET, "intent_hash", 180, 702))
    svg.append('<path d="M 490 800 L 700 800 L 700 415 L 900 415" fill="none" stroke="#A78BFA" stroke-opacity="0.85" stroke-width="2.2" marker-end="url(#arrow)"/>')
    svg.append('<rect x="500" y="774" width="390" height="22" rx="6" fill="#0B1020" stroke="#A78BFA" stroke-opacity="0.45"/>')
    svg.append(f'<text x="695" y="789" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{MUTED}">ML-DSA-65 signature → authorize_payment_pq</text>')
    svg.append(arrow(1115, 250, 1115, 320, AMBER, "set_policy / revoke", 990, 262))
    svg.append(arrow(1115, 510, 1115, 570, AMBER, "authorized payment", 1000, 522))
    svg.append('<path d="M 1330 415 L 1365 415 L 1365 800 L 1330 800" fill="none" stroke="#34D399" stroke-opacity="0.8" stroke-width="2.2" marker-end="url(#arrow)"/>')
    svg.append(f'<text x="1374" y="610" transform="rotate(-90 1374 610)" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{MUTED}">events</text>')
    svg.append('<path d="M 900 800 L 850 800 L 850 200 L 900 200" fill="none" stroke="#34D399" stroke-opacity="0.8" stroke-width="2.2" marker-end="url(#arrow)"/>')
    svg.append(f'<text x="838" y="500" transform="rotate(-90 838 500)" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{MUTED}">live status</text>')
    svg.append('</svg>')
    (OUT / "architecture.svg").write_text("\n".join(svg))


def data_flow_svg():
    w, h = 1400, 900
    svg = [svg_open(w, h, "Data Flow", "How one purchase moves from shopper intent to a verifiable on-chain receipt")]
    stages = [
        ("1", "Intent", ["voice / text request", "max amount stated"], CYAN),
        ("2", "Planner", ["LLM or deterministic", "only product_ids + max_amount"], VIOLET),
        ("3", "Host Pricing", ["catalog re-price", "provenance gate"], VIOLET),
        ("4", "Cart Freeze", ["cart hash", "shopper cap check"], CYAN),
        ("5", "PQ Intent", ["intent_hash", "ML-DSA-65 signature"], VIOLET),
        ("6", "Policy Check", ["caps · allowlist", "expiry · PQ verify"], GREEN),
        ("7", "Settlement", ["demo-native-xlm", "optional x402/USDC"], AMBER),
        ("8", "Receipt", ["cart + intent hash", "policy + settlement tx"], GREEN),
    ]
    coords = [(70, 160), (400, 160), (730, 160), (1060, 160), (1060, 500), (730, 500), (400, 500), (70, 500)]
    for (num, title, lines, color), (x, y) in zip(stages, coords):
        svg.append(f'<circle cx="{x+28}" cy="{y+28}" r="20" fill="{color}" fill-opacity="0.18" stroke="{color}" stroke-width="2"/>')
        svg.append(f'<text x="{x+28}" y="{y+34}" text-anchor="middle" font-family="{FONT}" font-size="16" font-weight="700" fill="{color}">{num}</text>')
        svg.append(box(x, y, 270, 120, title, lines, color))
    for i in range(3):
        x1, y1 = coords[i]
        x2, y2 = coords[i+1]
        svg.append(arrow(x1+270, y1+60, x2, y2+60, "#8FA3C7"))
    svg.append(arrow(1195, 280, 1195, 500, "#8FA3C7"))
    for i in range(4, 7):
        x1, y1 = coords[i]
        x2, y2 = coords[i+1]
        svg.append(arrow(x1, y1+60, x2+270, y2+60, "#8FA3C7"))
    svg.append('<text x="700" y="730" text-anchor="middle" font-family="Arial" font-size="16" fill="#9AA8C7">Trust boundary: the model sees only product IDs and a cap. The host owns prices and cart. The contract owns money authority.</text>')
    svg.append('<rect x="70" y="770" width="1260" height="70" rx="14" fill="#121A30" stroke="#34D399" stroke-opacity="0.5"/>')
    svg.append('<text x="100" y="800" font-family="Arial" font-size="14" font-weight="700" fill="#34D399">VERIFIABLE OUTPUT</text>')
    svg.append('<text x="100" y="824" font-family="Arial" font-size="13" fill="#E8ECF8">cart hash · intent hash · PQ verification · policy tx · settlement tx · explorer links</text>')
    svg.append('</svg>')
    (OUT / "data-flow.svg").write_text("\n".join(svg))


# ---------- GIF rendering ----------
def font(size, bold=False):
    path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf"
    return ImageFont.truetype(path, size)


def gif_box(d, xy, title, sub, color, active=False):
    x, y, w, h = xy
    fill = (22, 32, 60) if not active else (28, 43, 80)
    d.rounded_rectangle((x, y, x + w, y + h), radius=14, fill=fill, outline=color, width=4 if active else 2)
    d.text((x + 18, y + 16), title, font=font(18, True), fill=color)
    d.text((x + 18, y + 44), sub, font=font(13), fill=(220, 228, 246))


def lerp(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t))


def make_architecture_gif():
    w, h = 1200, 720
    frames = []
    boxes = [
        ((40, 120, 340, 80), "Shopper / Voice UI", "intent + max_amount", CYAN),
        ((40, 260, 340, 130), "Commerce OS Host", "pricing · provenance · cart hash", VIOLET),
        ((40, 450, 340, 100), "Agent CLI + Planner", "product_ids + max_amount", CYAN),
        ((40, 600, 340, 80), "ML-DSA-65 Signer", "FIPS 204 · guardrail-v1", VIOLET),
        ((820, 120, 340, 80), "Owner Dashboard", "status · revoke", AMBER),
        ((820, 260, 340, 150), "GuardrailPolicy", "caps · allowlist · revoke", GREEN),
        ((820, 470, 340, 80), "Settlement Rail", "demo-native-xlm", AMBER),
        ((820, 610, 340, 90), "Guardrail API", "events · x402 optional", GREEN),
    ]
    paths = [
        [(210, 200), (210, 260)],
        [(210, 390), (210, 450)],
        [(210, 550), (210, 600)],
        [(380, 640), (600, 640), (600, 335), (820, 335)],
        [(990, 200), (990, 260)],
        [(990, 410), (990, 470)],
        [(1160, 335), (1185, 335), (1185, 655), (1160, 655)],
        [(820, 655), (780, 655), (780, 160), (820, 160)],
    ]

    def point_on(path, t):
        segs = list(zip(path, path[1:]))
        total = sum(math.dist(a, b) for a, b in segs)
        target = total * t
        for a, b in segs:
            dseg = math.dist(a, b)
            if target <= dseg:
                return lerp(a, b, target / max(dseg, 1))
            target -= dseg
        return path[-1]

    for f in range(24):
        img = Image.new("RGB", (w, h), (8, 12, 25))
        d = ImageDraw.Draw(img)
        d.text((40, 32), "System Architecture", font=font(34, True), fill=(235, 239, 250))
        d.text((42, 74), "Guardrail Commerce OS · trust boundaries and on-chain settlement", font=font(16), fill=(154, 168, 199))
        active = (f // 3) % 4
        active_set = {0: {0}, 1: {1}, 2: {2, 3}, 3: {4, 5, 6, 7}}[active]
        for i, (xy, title, sub, color) in enumerate(boxes):
            gif_box(d, xy, title, sub, color, active=(i in active_set))
        for i, path in enumerate(paths):
            for a, b in zip(path, path[1:]):
                d.line([a, b], fill=(110, 130, 170), width=3)
            px, py = point_on(path, ((f / 24) + i * 0.12) % 1)
            color = (251, 191, 36) if i in (3, 4, 5, 6) else (56, 189, 248)
            d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=color)
        frames.append(img)
    frames[0].save(OUT / "architecture.gif", save_all=True, append_images=frames[1:], duration=170, loop=0, optimize=True)


def make_dataflow_gif():
    w, h = 1200, 640
    frames = []
    stages = [
        ("1  Intent", "voice / text", CYAN),
        ("2  Planner", "product_ids + cap", VIOLET),
        ("3  Host Pricing", "catalog + provenance", VIOLET),
        ("4  Cart Freeze", "hash + cap check", CYAN),
        ("5  PQ Intent", "ML-DSA-65 signature", VIOLET),
        ("6  Policy Check", "caps + allowlist", GREEN),
        ("7  Settlement", "demo-native-xlm", AMBER),
        ("8  Receipt", "hashes + explorer", GREEN),
    ]
    coords = [(40, 140), (320, 140), (600, 140), (880, 140), (880, 420), (600, 420), (320, 420), (40, 420)]
    connectors = [
        ((280, 195), (320, 195)),
        ((560, 195), (600, 195)),
        ((840, 195), (880, 195)),
        ((1000, 250), (1000, 420)),
        ((880, 475), (840, 475)),
        ((600, 475), (560, 475)),
        ((320, 475), (280, 475)),
    ]

    def point_on(t):
        total = sum(math.dist(a, b) for a, b in connectors)
        target = total * t
        for a, b in connectors:
            dseg = math.dist(a, b)
            if target <= dseg:
                return lerp(a, b, target / max(dseg, 1))
            target -= dseg
        return connectors[-1][1]

    for f in range(32):
        img = Image.new("RGB", (w, h), (8, 12, 25))
        d = ImageDraw.Draw(img)
        d.text((40, 30), "Data Flow", font=font(34, True), fill=(235, 239, 250))
        d.text((42, 72), "One purchase: shopper intent → on-chain policy → settlement → receipt", font=font(16), fill=(154, 168, 199))
        active = int(f / 4) % 8
        for i, ((title, sub, color), (x, y)) in enumerate(zip(stages, coords)):
            d.rounded_rectangle((x, y, x + 240, y + 110), radius=14, fill=(28, 43, 80) if i == active else (18, 26, 48), outline=color, width=4 if i == active else 2)
            d.text((x + 18, y + 18), title, font=font(18, True), fill=color)
            d.text((x + 18, y + 56), sub, font=font(12), fill=(220, 228, 246))
        for a, b in connectors:
            d.line([a, b], fill=(110, 130, 170), width=3)
        px, py = point_on((f / 32) % 1)
        d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=(251, 191, 36), outline=(255, 255, 255), width=2)
        frames.append(img)
    frames[0].save(OUT / "data-flow.gif", save_all=True, append_images=frames[1:], duration=150, loop=0, optimize=True)


if __name__ == "__main__":
    banner()
    logo()
    architecture_svg()
    data_flow_svg()
    make_architecture_gif()
    make_dataflow_gif()
    print("README assets written to", OUT)
