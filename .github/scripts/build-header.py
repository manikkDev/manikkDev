"""Builds the hero section SVGs: assets/header.tpl.svg and assets/ui/social-*.svg.

Fonts are subset and embedded so the art renders identically on every OS
(GitHub serves SVGs as <img>, which can't load web fonts). All fonts are SIL OFL.
Run locally after a design change:  python .github/scripts/build-header.py
gen-header.py (CI) then fills the live data into assets/header.svg.
"""
import base64, io, json, os, sys
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib import instancer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
WIN = "C:/Windows/Fonts/"
USER_FONTS = os.path.expandvars("%LOCALAPPDATA%/Microsoft/Windows/Fonts/")
FONTS = {  # family -> (file, variable wght or None)
    "HOrb": (WIN + "Orbitron-Black.ttf", None),
    "HOrbB": (WIN + "Orbitron-Bold.ttf", None),
    "HExo": (WIN + "Exo2-SemiBold.ttf", None),
    "HExoB": (WIN + "Exo2-Bold.ttf", None),
    "HMono": (USER_FONTS + "GeistMono[wght].ttf", 500),
}
FALLBACK = {
    "HOrb": "'Orbitron','Segoe UI',Arial,sans-serif",
    "HOrbB": "'Orbitron','Segoe UI',Arial,sans-serif",
    "HExo": "'Exo 2','Segoe UI',Arial,sans-serif",
    "HExoB": "'Exo 2','Segoe UI',Arial,sans-serif",
    "HMono": "'Geist Mono','Cascadia Code',Consolas,monospace",
}
_cache = {}


def font(fam):
    if fam not in _cache:
        path, wght = FONTS[fam]
        f = TTFont(path)
        if wght:
            f = instancer.instantiateVariableFont(f, {"wght": wght})
        _cache[fam] = f
    return _cache[fam]


def width(fam, text, size, ls=0.0):
    f = font(fam)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    missing = [c for c in text if ord(c) not in cmap]
    assert not missing, f"{fam} lacks glyphs {missing}"
    return sum(hmtx[cmap[ord(c)]][0] for c in text) * size / upm + ls * len(text)


def font_face(fam, chars):
    buf = io.BytesIO()
    f = TTFont(io.BytesIO(_save(font(fam))))
    opts = subset.Options()
    opts.flavor = "woff"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    s = subset.Subsetter(opts)
    s.populate(text="".join(sorted(set(chars))))
    s.subset(f)
    f.flavor = "woff"
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:'{fam}';src:url(data:font/woff;base64,{b64}) format('woff');}}"


def _save(f):
    b = io.BytesIO()
    f.save(b)
    return b.getvalue()


class Doc:
    """Collects the text used per font so the subsets hold exactly what is drawn."""

    def __init__(self):
        self.used = {k: set() for k in FONTS}

    def t(self, fam, x, y, size, text, fill, ls=0, anchor="start", extra=""):
        self.used[fam].update(text)
        esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        return (f'<text class="{fam}" x="{x:g}" y="{y:g}" font-size="{size:g}" '
                f'letter-spacing="{ls:g}" fill="{fill}"{a}{extra}>{esc}</text>')

    def css(self, extra_chars=None):
        extra_chars = extra_chars or {}
        faces, classes = [], []
        for fam in FONTS:
            chars = self.used[fam] | set(extra_chars.get(fam, ""))
            if chars:
                faces.append(font_face(fam, chars))
                classes.append(f".{fam}{{font-family:'{fam}',{FALLBACK[fam]};}}")
        return "\n".join(faces + classes)


CY, MG, YL, GR = "#00F5FF", "#FF2BF5", "#FFD23F", "#3DFF7A"
INK, MUTED, DIM = "#E8F1FF", "#8D9BB4", "#4C5A73"
REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"

# ---------------------------------------------------------------- header
W, H = 1200, 508
CX0, CX1 = 6, 1194          # card edges; social row pills share these edges
L, R = 64, 1136             # content margins
ASCII = "".join(chr(c) for c in range(32, 127)) + "·×…—"
DYNAMIC = {"HExoB": ASCII, "HMono": ASCII, "HOrbB": ASCII}   # families gen-header.py writes live text in
NOW = (756, 88, 380, 316)   # Now-building card; gen-header.py draws inside it


def header():
    d = Doc()
    o = []

    name1, name2 = "MANIKARAJ", "ANBURAJ"
    ls_name, size = 6, 72
    assert width("HOrb", name1, size, ls_name) <= 670

    roles = ["GAME DEVELOPER", "FULL-STACK ENGINEER", "CONTENT CREATOR"]
    lines = [
        "Building games in Roblox, Unity & Unreal Engine",
        "Shipping full-stack products with React, Node & TS",
        "3× winner · CodeCrafters · Enigma · Pitch League",
        "Jr. Game Co-ordinator @ SIES GST",
        "Editing & motion design on YouTube · @swertzyt",
    ]

    # ---- background
    o.append(f'<rect x="{CX0}" y="0.5" width="{CX1-CX0}" height="{H-1}" rx="18" fill="url(#bg)"/>')
    o.append('<g clip-path="url(#card)">')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#dots)"/>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#gC)"/><rect width="{W}" height="{H}" fill="url(#gM)"/>')

    hz, fy = 330, 424
    fl = [f'<line x1="600" y1="{hz}" x2="{600 + i * 160}" y2="{fy}"/>' for i in range(-9, 10)]
    for k in range(1, 8):
        y = hz + (fy - hz) * (k / 7) ** 1.8
        fl.append(f'<line x1="0" y1="{y:.1f}" x2="{W}" y2="{y:.1f}"/>')
    o.append(f'<g mask="url(#floorMask)" stroke="#2A3F6E" stroke-width="1">{"".join(fl)}'
             f'<rect class="floorRun" x="0" y="{hz}" width="{W}" height="1.5" fill="{CY}" stroke="none"/></g>')
    pts = [(120, 2.0, CY, 11, 1), (260, 1.4, MG, 14, 5), (430, 1.8, CY, 12, 8), (590, 1.3, YL, 16, 3),
           (690, 1.6, CY, 13, 10), (1150, 1.5, MG, 15, 6), (40, 1.3, GR, 17, 2)]
    for x, r, c, dur, dl in pts:
        o.append(f'<circle class="pt" cx="{x}" cy="{fy}" r="{r}" fill="{c}" style="animation-duration:{dur}s;animation-delay:-{dl}s"/>')

    # ---- top bar
    o.append(f'<g transform="translate({L},30)"><path d="M6 0 L12 6 L6 12 L0 6Z" fill="none" stroke="{CY}" stroke-width="1.4"/>'
             f'<circle cx="6" cy="6" r="1.6" fill="{CY}"/></g>')
    o.append(d.t("HMono", L + 22, 41, 12.5, "MANIK.DEV", MUTED, 3))
    o.append(d.t("HMono", L + 22 + width("HMono", "MANIK.DEV", 12.5, 3) + 12, 41, 12.5, "/  GAME DEV · WEB · CONTENT", DIM, 3))
    d.used["HMono"].update("SYNCED 0123456789 JANFEBMRPYULGOCTSVD")
    o.append(f'<text class="HMono" x="{R}" y="41" font-size="12.5" letter-spacing="3" fill="{MUTED}" text-anchor="end">{{{{SYNCED}}}}</text>')
    o.append(f'<rect x="{L}" y="60" width="{R-L}" height="1" fill="url(#hair)"/>')

    # ---- left column
    o.append(f'<rect x="{L}" y="103" width="18" height="2" fill="{MG}"/>')
    x = L + 28
    for i, (txt, col) in enumerate((("PLAYER 01", MG), ("EST. 2024", DIM), ("3× WINNER", YL))):
        if i:
            o.append(f'<circle cx="{x + 13:.1f}" cy="104" r="1.6" fill="{DIM}"/>')
            x += 26
        o.append(d.t("HMono", x, 108, 13.5, txt, col, 4))
        x += width("HMono", txt, 13.5, 4) - 4   # drop trailing letter-spacing

    ys = (186, 186 + round(size * 1.08))
    for txt, y in zip((name1, name2), ys):
        common = f' font-size="{size}" letter-spacing="{ls_name}"'
        d.used["HOrb"].update(txt)
        o.append(f'<text class="HOrb" x="{L}" y="{y}"{common} fill="{CY}" opacity=".5" filter="url(#bloom)">{txt}</text>')
        o.append(f'<g class="gC"><text class="HOrb" x="{L - 2}" y="{y}"{common} fill="{CY}" opacity=".55">{txt}</text></g>')
        o.append(f'<g class="gM"><text class="HOrb" x="{L + 2}" y="{y}"{common} fill="{MG}" opacity=".5">{txt}</text></g>')
        o.append(f'<text class="HOrb" x="{L}" y="{y}"{common} fill="url(#nameFill)">{txt}</text>')

    ry = ys[1] + 46
    x = L
    for i, role in enumerate(roles):
        if i:
            o.append(f'<rect x="{x + 8:.1f}" y="{ry - 8.5}" width="5" height="5" fill="{MG}" transform="rotate(45 {x + 10.5:.1f} {ry - 6})"/>')
            x += 21
        o.append(d.t("HExo", x, ry, 16, role, "#C3D5EE", 2.4))
        x += width("HExo", role, 16, 2.4)
    assert x < 720, x

    ty = ry + 42
    tx = L + 22
    o.append(d.t("HMono", L, ty, 15, ">", GR, 0))
    n = len(lines)
    cyc = 4.5 * n
    span = 100 / n
    curkf = []
    for i, line in enumerate(lines):
        w = width("HMono", line, 15, 0.4)
        assert tx + w < 730, line
        steps = len(line)
        dl = f"-{cyc - i * cyc / n:g}s"
        curkf.append(f"@keyframes tcur{i}{{0%{{transform:translateX(0)}}{span*.36:.2f}%,{span*.84:.2f}%{{transform:translateX({w:.1f}px)}}{span*.96:.2f}%,100%{{transform:translateX(0)}}}}")
        o.append(f'<clipPath id="tc{i}"><rect class="tclip" x="{tx}" y="{ty - 16}" width="{w + 2:.1f}" height="22" '
                 f'style="transform-origin:{tx}px 0;animation-delay:{dl};animation-timing-function:steps({steps},end)"/></clipPath>')
        o.append(f'<g class="tline{" first" if i == 0 else ""}" style="animation-delay:{dl}">'
                 + d.t("HMono", tx, ty, 15, line, "#8FEFFF", 0.4, extra=f' clip-path="url(#tc{i})"')
                 + f'<rect class="tcur" x="{tx + 2}" y="{ty - 13}" width="8" height="16" fill="{CY}" '
                 f'style="animation-name:tcur{i},blink;animation-delay:{dl},0s;animation-timing-function:steps({steps},end),steps(1)"/></g>')

    # ---- Now-building card frame (contents: {{NOW_CARD}} from gen-header.py)
    x0, y0, cw, ch = NOW
    o.append(f'<rect x="{x0}" y="{y0}" width="{cw}" height="{ch}" rx="14" fill="#0A1020" fill-opacity=".88" stroke="#1D2A44"/>')
    o.append(f'<rect class="cardScan" x="{x0 + 1}" y="{y0}" width="{cw - 2}" height="40" fill="url(#scanG)"/>')
    o.append(f'<rect x="{x0 + 20}" y="{y0}" width="{cw - 40}" height="1.5" fill="url(#hairC)"/>')
    for px, py, dx, dy in ((x0, y0, 1, 1), (x0 + cw, y0, -1, 1), (x0, y0 + ch, 1, -1), (x0 + cw, y0 + ch, -1, -1)):
        o.append(f'<path d="M{px + dx * 2} {py + dy * 16} V{py + dy * 2} H{px + dx * 16}" fill="none" stroke="{CY}" stroke-width="1.5" opacity=".7"/>')
    o.append(f'<g transform="translate({x0 + 24},{y0 + 21})" fill="none" stroke="{CY}" stroke-width="1.4" stroke-linejoin="round">'
             f'<path d="M1 5 L7 1 L13 5 L13 9 L7 13 L1 9Z"/><path d="M1 5 L7 9 L13 5 M7 9 V13"/></g>')
    o.append(d.t("HMono", x0 + 46, y0 + 32.5, 12.5, "NOW BUILDING", MUTED, 2.6))
    o.append(f'<rect x="{x0 + 24}" y="{y0 + 50}" width="{cw - 48}" height="1" fill="#1D2A44"/>')
    o.append("{{NOW_CARD}}")

    # ---- footer HUD: live stats
    fy0 = fy
    o.append(f'<rect x="0" y="{fy0}" width="{W}" height="{H - fy0}" fill="#070B16" fill-opacity=".92"/>')
    o.append(f'<rect x="0" y="{fy0}" width="{W}" height="1" fill="url(#hair)"/>')
    stats = [("PROFILE VIEWS", "{{VIEWS}}", CY, "eye"), ("FOLLOWERS", "{{FOLLOWERS}}", MG, "user"),
             ("STARS EARNED", "{{STARS}}", YL, "star"), ("PUBLIC REPOS", "{{REPOS}}", CY, "cube"),
             ("CONTRIBUTIONS · 1Y", "{{CONTRIB}}", GR, "bolt")]
    icons = {
        "eye": '<path d="M1 7 C4 2.2 12 2.2 15 7 C12 11.8 4 11.8 1 7Z" fill="none"/><circle cx="8" cy="7" r="2.2" stroke="none" fill="currentColor"/>',
        "user": '<circle cx="8" cy="4.2" r="3" fill="none"/><path d="M2 14 C2 9.8 5 8.6 8 8.6 C11 8.6 14 9.8 14 14" fill="none"/>',
        "star": '<path d="M8 1 L10 5.6 L15 6 L11.2 9.2 L12.4 14 L8 11.3 L3.6 14 L4.8 9.2 L1 6 L6 5.6Z" fill="none" stroke-linejoin="round"/>',
        "cube": '<path d="M8 1 L14.5 4.5 V11.5 L8 15 L1.5 11.5 V4.5Z M1.5 4.5 L8 8 L14.5 4.5 M8 8 V15" fill="none" stroke-linejoin="round"/>',
        "bolt": '<path d="M9.5 1 L3 9 H8 L6.5 15 L13 7 H8Z" fill="none" stroke-linejoin="round"/>',
    }
    cell = (R - L) / len(stats)
    for k, (lab, val, col, ic) in enumerate(stats):
        cx = L + k * cell
        if k:
            o.append(f'<rect x="{cx - 20:.1f}" y="{fy0 + 26}" width="1" height="36" fill="#1D2A44"/>')
        o.append(f'<g transform="translate({cx:.1f},{fy0 + 27})" stroke="{col}" color="{col}" stroke-width="1.4" opacity=".9">{icons[ic]}</g>')
        o.append(d.t("HMono", cx + 24, fy0 + 38, 12, lab, MUTED, 1.8))
        o.append(f'<text class="HOrbB" x="{cx + 24:.1f}" y="{fy0 + 66}" font-size="22" letter-spacing="1.5" fill="{col}">{val}</text>')

    o.append(f'<rect class="sweep" x="-200" y="0" width="160" height="{fy0}" fill="url(#sweepG)"/>')
    o.append('</g>')
    o.append(f'<rect x="{CX0 + .5}" y="1" width="{CX1 - CX0 - 1}" height="{H - 2}" rx="17.5" fill="none" stroke="#1C2740"/>')
    o.append(f'<rect x="{CX0 + 40}" y="0.5" width="{CX1 - CX0 - 80}" height="1.5" fill="url(#hairC)"/>')

    css = d.css(DYNAMIC) + f"""
.pulse{{animation:pulse 2.2s ease-in-out infinite}}
.pt{{animation:rise linear infinite;opacity:0}}
.floorRun{{animation:floorRun 5s cubic-bezier(.5,0,1,1) infinite;opacity:0}}
.gC{{animation:gC 8s steps(1) infinite}} .gM{{animation:gM 8s steps(1) infinite}}
.tclip{{animation:tclip {cyc:g}s infinite}}
.tline{{animation:tline {cyc:g}s infinite;opacity:0}} .tline.first{{opacity:1}}
.tcur{{animation-duration:{cyc:g}s,1s;animation-iteration-count:infinite}}
.cardScan{{animation:cardScan 6s ease-in-out infinite;opacity:0}}
.sweep{{animation:sweep 12s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
@keyframes rise{{0%{{transform:translateY(0);opacity:0}}15%{{opacity:.8}}100%{{transform:translateY(-320px);opacity:0}}}}
@keyframes floorRun{{0%{{transform:translateY(0);opacity:0}}20%{{opacity:.6}}100%{{transform:translateY(94px);opacity:.1}}}}
@keyframes gC{{0%,90%,93.5%,100%{{transform:none}}90.5%{{transform:translate(-5px,0)}}91.5%{{transform:translate(3px,-1px)}}92.5%{{transform:translate(-2px,1px)}}}}
@keyframes gM{{0%,90%,93.5%,100%{{transform:none}}90.5%{{transform:translate(5px,1px)}}91.5%{{transform:translate(-3px,1px)}}92.5%{{transform:translate(2px,-1px)}}}}
@keyframes tline{{0%,{span - .1:.2f}%{{opacity:1}}{span:.2f}%,100%{{opacity:0}}}}
@keyframes tclip{{0%{{transform:scaleX(0)}}{span*.36:.2f}%,{span*.84:.2f}%{{transform:scaleX(1)}}{span*.96:.2f}%,100%{{transform:scaleX(0)}}}}
{chr(10).join(curkf)}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes cardScan{{0%{{transform:translateY(0);opacity:0}}10%{{opacity:1}}60%{{transform:translateY({ch - 40}px);opacity:.6}}70%,100%{{transform:translateY({ch - 40}px);opacity:0}}}}
@keyframes sweep{{0%{{transform:translateX(0) skewX(-16deg)}}35%,100%{{transform:translateX(1500px) skewX(-16deg)}}}}
{REDUCED}"""

    defs = f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#070A14"/><stop offset=".6" stop-color="#0B0A1C"/><stop offset="1" stop-color="#06070E"/></linearGradient>
<radialGradient id="gC" cx=".8" cy=".3" r=".5"><stop offset="0" stop-color="{CY}" stop-opacity=".13"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></radialGradient>
<radialGradient id="gM" cx=".12" cy=".95" r=".55"><stop offset="0" stop-color="{MG}" stop-opacity=".11"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="#9DB8FF" fill-opacity=".08"/></pattern>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".55"/></linearGradient>
<mask id="floorMask" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect x="0" y="{hz}" width="{W}" height="{fy - hz}" fill="url(#fade)"/></mask>
<linearGradient id="nameFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#C8F6FF"/><stop offset="1" stop-color="#3FD8FF"/></linearGradient>
<linearGradient id="hair" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".3" stop-color="{CY}" stop-opacity=".35"/><stop offset=".7" stop-color="{MG}" stop-opacity=".35"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="hairC" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".5" stop-color="{CY}" stop-opacity=".9"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="scanG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset="1" stop-color="{CY}" stop-opacity=".06"/></linearGradient>
<linearGradient id="sweepG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="bloom" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="9"/></filter>
<clipPath id="card"><rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{H - 1}" rx="18"/></clipPath>
<style><![CDATA[
{css}
]]></style>
</defs>"""
    alt = "Manikaraj Anburaj — Game Developer, Full-Stack Engineer, Content Creator. Live: what I'm building now."
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{alt}">\n'
           f'<title>{alt}</title>\n{defs}\n' + "\n".join(o) + "\n</svg>\n")
    open(os.path.join(ROOT, "assets", "header.tpl.svg"), "w", encoding="utf-8").write(svg)

    # advance widths (em) for the live text gen-header.py lays out
    glyphs = {}
    for fam, chars in {**DYNAMIC, "HExo": ASCII, "HOrb": ASCII}.items():
        f = font(fam)
        cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
        glyphs[fam] = {c: round(hmtx[cmap[ord(c)]][0] / upm, 4) for c in chars if ord(c) in cmap}
    json.dump(glyphs, open(os.path.join(ROOT, ".github", "scripts", "glyphs.json"), "w", encoding="utf-8"), separators=(",", ":"))


# ---------------------------------------------------------------- player profile
PH = 488


def profile():
    d = Doc()
    o = []
    o.append(f'<rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{PH - 1}" rx="18" fill="url(#bg)"/>')
    o.append('<g clip-path="url(#card)">')
    o.append(f'<rect width="{W}" height="{PH}" fill="url(#dots)"/><rect width="{W}" height="{PH}" fill="url(#gC)"/><rect width="{W}" height="{PH}" fill="url(#gM)"/>')

    # ---- column A: avatar in a hex frame
    cx, cy, r = 216, 196, 128
    import math

    def hexpts(rad):
        return " ".join(f"{cx + rad * math.cos(math.radians(60 * k)):.1f},{cy + rad * math.sin(math.radians(60 * k)):.1f}" for k in range(6))
    o.append(f'<polygon points="{hexpts(r + 2)}" fill="none" stroke="{CY}" stroke-width="6" opacity=".35" filter="url(#soft)"/>')
    o.append(f'<polygon class="flow" points="{hexpts(r + 16)}" fill="none" stroke="url(#ring)" stroke-width="1.5" stroke-dasharray="18 12"/>')
    o.append(f'<g clip-path="url(#hexClip)"><rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" fill="#0A1020"/>'
             f'<image href="{{{{AVATAR}}}}" x="{cx - r}" y="{cy - r * .866:.1f}" width="{2 * r}" height="{2 * r}" preserveAspectRatio="xMidYMin slice"/>'
             f'<rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" fill="url(#scan)"/>'
             f'<rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" fill="url(#tint)"/>'
             f'<rect class="avScan" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="26" fill="url(#avBeam)"/></g>')
    o.append(f'<polygon points="{hexpts(r)}" fill="none" stroke="url(#ring)" stroke-width="3"/>')
    for k in range(6):
        vx, vy = cx + (r) * math.cos(math.radians(60 * k)), cy + r * math.sin(math.radians(60 * k))
        col = CY if k % 2 == 0 else MG
        o.append(f'<circle class="pulse" cx="{vx:.1f}" cy="{vy:.1f}" r="4" fill="{col}" style="animation-delay:-{k * .35:.2f}s"/>')
    # handle pill on the bottom vertex
    handle = "@manikkDev"
    pw = width("HMono", handle, 15, 1) + 36
    o.append(f'<rect x="{cx - pw / 2:.1f}" y="{cy + r * .866 - 16:.1f}" width="{pw:.1f}" height="32" rx="16" fill="#0A1020" stroke="{CY}" stroke-opacity=".6"/>')
    o.append(d.t("HMono", cx, cy + r * .866 + 5.5, 15, handle, CY, 1, "middle"))

    name = "MANIKARAJ ANBURAJ"
    nsize = 26
    while width("HOrb", name, nsize, 2) > 304:
        nsize -= 0.5
    o.append(d.t("HOrb", cx, 362, nsize, name, INK, 2, "middle"))
    chips = [("GAME DEV", CY), ("FULL-STACK", MG), ("CREATOR", YL)]
    cws = [width("HMono", c, 12.5, 1.6) + 20 for c, _ in chips]
    x = cx - (sum(cws) + 8 * (len(chips) - 1)) / 2
    for (c, col), cw in zip(chips, cws):
        o.append(f'<rect x="{x:.1f}" y="378" width="{cw:.1f}" height="26" rx="6" fill="{col}" fill-opacity=".09" stroke="{col}" stroke-opacity=".4"/>')
        o.append(d.t("HMono", x + 10, 395.5, 12.5, c, col, 1.6))
        x += cw + 8

    # dividers
    for x in (400, 784):
        o.append(f'<rect x="{x}" y="44" width="1" height="358" fill="url(#vhair)"/>')

    # ---- column B: dossier
    bx = 432
    o.append(d.t("HMono", bx, 66, 13, "DOSSIER", MUTED, 3.5))
    o.append(f'<rect x="{bx}" y="80" width="320" height="1" fill="#1D2A44"/>')
    rows = [("CLASS", "Game Dev + Full-Stack"), ("ROLE", "Jr. Game Co-ordinator"), ("GUILD", "SIES GST · Navi Mumbai"),
            ("DEGREE", "B.E. Computer Engineering"), ("TROPHIES", "3× Hackathon Winner"), ("ON GITHUB SINCE", "May 2024")]
    for i, (lab, val) in enumerate(rows):
        y = 110 + i * 49
        o.append(d.t("HMono", bx, y, 12.5, lab, MUTED, 2.6))
        col = YL if lab == "TROPHIES" else INK
        assert width("HExo", val, 19, 0.4) <= 320, val
        o.append(d.t("HExo", bx, y + 23, 19, val, col, 0.4))

    # ---- column C: attributes
    ax, ar = 816, 1136
    o.append(d.t("HMono", ax, 66, 13, "ATTRIBUTES", MUTED, 3.5))
    o.append(f'<rect x="{ax}" y="80" width="{ar - ax}" height="1" fill="#1D2A44"/>')
    attrs = [("ROBLOX · LUAU", 90, CY), ("UNITY · C#", 85, CY), ("UNREAL · C++", 70, CY),
             ("REACT · TYPESCRIPT", 90, MG), ("NODE · EXPRESS", 88, MG), ("VIDEO · MOTION", 87, YL)]
    seg, gap = 24, 3
    sw = ((ar - ax) - gap * (seg - 1)) / seg
    for i, (lab, val, col) in enumerate(attrs):
        y = 110 + i * 49
        o.append(d.t("HMono", ax, y, 14, lab, "#C9D6EA", 1.4))
        d.used["HOrbB"].update(str(val))
        o.append(f'<text class="HOrbB" x="{ar}" y="{y + 1}" font-size="17" letter-spacing="1" fill="{col}" text-anchor="end">{val}</text>')
        lit = round(seg * val / 100)
        segs = "".join(f'<rect x="{ax + k * (sw + gap):.2f}" y="{y + 12}" width="{sw:.2f}" height="9" rx="1.5" fill="{col if k < lit else "#16203A"}"/>' for k in range(seg))
        o.append(f'<g class="fill" style="animation-delay:{.15 + i * .12:.2f}s;transform-origin:{ax}px 0">{segs}</g>')

    # ---- footer quote
    fy0 = 424
    o.append(f'<rect x="0" y="{fy0}" width="{W}" height="{PH - fy0}" fill="#070B16" fill-opacity=".92"/>')
    o.append(f'<rect x="0" y="{fy0}" width="{W}" height="1" fill="url(#hair)"/>')
    o.append(d.t("HMono", L, fy0 + 38, 15, ">", GR, 0))
    quote = "I design and ship interactive systems — from gameplay loops to full-stack products."
    o.append(d.t("HMono", L + 22, fy0 + 38, 15, quote, "#B7CCEA", 0.3))
    o.append(f'<rect class="blink1" x="{L + 26 + width("HMono", quote, 15, 0.3):.1f}" y="{fy0 + 25}" width="8" height="16" fill="{CY}"/>')
    o.append(f'<rect class="sweep" x="-200" y="0" width="160" height="{fy0}" fill="url(#sweepG)"/>')
    o.append('</g>')
    o.append(f'<rect x="{CX0 + .5}" y="1" width="{CX1 - CX0 - 1}" height="{PH - 2}" rx="17.5" fill="none" stroke="#1C2740"/>')
    o.append(f'<rect x="{CX0 + 40}" y="0.5" width="{CX1 - CX0 - 80}" height="1.5" fill="url(#hairC)"/>')

    css = d.css() + f"""
.pulse{{animation:pulse 2.4s ease-in-out infinite}}
.flow{{animation:flow 6s linear infinite}}
.fill{{animation:fill 1.1s cubic-bezier(.2,.8,.2,1) both}}
.avScan{{animation:avScan 5s ease-in-out infinite;opacity:0}}
.blink1{{animation:blink 1s steps(1) infinite}}
.sweep{{animation:sweep 12s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
@keyframes flow{{to{{stroke-dashoffset:-120}}}}
@keyframes fill{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@keyframes avScan{{0%{{transform:translateY(0);opacity:0}}10%{{opacity:1}}70%{{transform:translateY({2 * r - 26}px);opacity:.8}}80%,100%{{transform:translateY({2 * r - 26}px);opacity:0}}}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes sweep{{0%{{transform:translateX(0) skewX(-16deg)}}35%,100%{{transform:translateX(1500px) skewX(-16deg)}}}}
{REDUCED}"""
    defs = f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#070A14"/><stop offset=".6" stop-color="#0B0A1C"/><stop offset="1" stop-color="#06070E"/></linearGradient>
<radialGradient id="gC" cx=".18" cy=".35" r=".45"><stop offset="0" stop-color="{CY}" stop-opacity=".12"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></radialGradient>
<radialGradient id="gM" cx=".9" cy=".9" r=".5"><stop offset="0" stop-color="{MG}" stop-opacity=".09"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="#9DB8FF" fill-opacity=".08"/></pattern>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".12"/></pattern>
<linearGradient id="tint" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="#0A1020" stop-opacity="0"/><stop offset="1" stop-color="#0A1020" stop-opacity=".75"/></linearGradient>
<linearGradient id="avBeam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset="1" stop-color="{CY}" stop-opacity=".12"/></linearGradient>
<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CY}"/><stop offset=".55" stop-color="#5B3CFF"/><stop offset="1" stop-color="{MG}"/></linearGradient>
<linearGradient id="hair" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".3" stop-color="{CY}" stop-opacity=".35"/><stop offset=".7" stop-color="{MG}" stop-opacity=".35"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="vhair" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1D2A44" stop-opacity="0"/><stop offset=".2" stop-color="#22324F"/><stop offset=".8" stop-color="#22324F"/><stop offset="1" stop-color="#1D2A44" stop-opacity="0"/></linearGradient>
<linearGradient id="hairC" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".5" stop-color="{CY}" stop-opacity=".9"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="sweepG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="8"/></filter>
<clipPath id="card"><rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{PH - 1}" rx="18"/></clipPath>
<clipPath id="hexClip"><polygon points="{hexpts(r)}"/></clipPath>
<style><![CDATA[
{css}
]]></style>
</defs>"""
    alt = "Player profile: Manikaraj Anburaj (@manikkDev). Game Dev + Full-Stack, Jr. Game Co-ordinator at SIES GST, B.E. Computer Engineering, 3x hackathon winner."
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{PH}" viewBox="0 0 {W} {PH}" role="img" aria-label="{alt}">\n'
           f'<title>{alt}</title>\n{defs}\n' + "\n".join(o) + "\n</svg>\n")
    open(os.path.join(ROOT, "assets", "profile.tpl.svg"), "w", encoding="utf-8").write(svg)


# ---------------------------------------------------------------- arsenal
OR, VI = "#FF9F43", "#9D7BFF"
ARSENAL = [
    ("GAME DEV", CY, [("roblox", "Roblox Studio"), ("unity", "Unity"), ("unrealengine", "Unreal Engine"),
                      ("godotengine", "Godot"), ("blender", "Blender"), ("threedotjs", "Three.js")]),
    ("LANGUAGES", MG, [("lua", "Luau"), ("_csharp", "C#"), ("cplusplus", "C++"),
                       ("typescript", "TypeScript"), ("javascript", "JavaScript"), ("python", "Python")]),
    ("FRONTEND", YL, [("react", "React"), ("nextdotjs", "Next.js"), ("tailwindcss", "Tailwind CSS"),
                      ("vite", "Vite"), ("shadcnui", "shadcn/ui"), ("framer", "Framer Motion")]),
    ("BACKEND & DATA", GR, [("nodedotjs", "Node.js"), ("express", "Express"), ("mongodb", "MongoDB"),
                            ("firebase", "Firebase"), ("mysql", "MySQL"), ("redis", "Redis")]),
    ("VIDEO & DESIGN", OR, [("_ae", "After Effects"), ("_pr", "Premiere Pro"), ("_resolve", "DaVinci Resolve"),
                            ("_remotion", "Remotion"), ("figma", "Figma"), ("_capcut", "CapCut")]),
    ("TOOLING", VI, [("git", "Git"), ("githubactions", "GitHub Actions"), ("docker", "Docker"),
                     ("vercel", "Vercel"), ("visualstudiocode", "VS Code"), ("postman", "Postman")]),
]


def lift(hexc):
    """Brightens brand colours too dark to read on the navy background."""
    r, g, b = (int(hexc[i:i + 2], 16) for i in (0, 2, 4))
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    if lum >= 0.38:
        return f"#{hexc}"
    k = 0.38 - lum + 0.25
    mix = lambda c: round(c + (255 - c) * min(k, .85))
    return f"#{mix(r):02X}{mix(g):02X}{mix(b):02X}"


def tool_icon(d, key, x, y, s):
    """Icon at (x,y) sized s (24-unit art). Returns (svg, colour)."""
    k = s / 24
    if key in ("_ae", "_pr", "_capcut"):
        lab, col, bg = {"_ae": ("Ae", "#9999FF", "#00005B"), "_pr": ("Pr", "#EA77FF", "#2A0634"),
                        "_capcut": ("Cc", "#E8F1FF", "#111111")}[key]
        d.used["HExoB"].update(lab)
        return (f'<g transform="translate({x},{y}) scale({k:.4f})"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}" stroke="{col}" stroke-width="1.4"/>'
                f'<text class="HExoB" x="12" y="16.3" font-size="11.5" text-anchor="middle" fill="{col}">{lab}</text></g>'), col
    if key == "_csharp":
        d.used["HExoB"].update("C#")
        return (f'<g transform="translate({x},{y}) scale({k:.4f})"><path d="M12 1 L21.5 6.5 V17.5 L12 23 L2.5 17.5 V6.5Z" fill="#9B4F96"/>'
                f'<text class="HExoB" x="12" y="16" font-size="10" text-anchor="middle" fill="#fff">C#</text></g>'), "#C27BC0"
    if key == "_resolve":
        return (f'<g transform="translate({x},{y}) scale({k:.4f})" fill-opacity=".9"><circle cx="12" cy="7.5" r="5.5" fill="#F7A325"/>'
                f'<circle cx="7" cy="16" r="5.5" fill="#3FC1C9"/><circle cx="17" cy="16" r="5.5" fill="#E8536B"/></g>'), "#F7A325"
    if key == "_remotion":
        return (f'<g transform="translate({x},{y}) scale({k:.4f})" stroke-linejoin="round"><path d="M5 3.5 L20 12 L5 20.5Z" fill="#0B84F3" stroke="#0B84F3" stroke-width="2.4"/>'
                f'<path d="M3 6.5 L14.5 13 L3 19.5" fill="none" stroke="#7CC4FF" stroke-width="1.6"/></g>'), "#0B84F3"
    ic = ICONS[key]
    col = lift(ic["hex"])
    return f'<g transform="translate({x},{y}) scale({k:.4f})" fill="{col}"><path d="{ic["path"]}"/></g>', col


def arsenal():
    global ICONS
    ICONS = json.load(open(os.path.join(ROOT, "si-icons.json"), encoding="utf-8"))
    d = Doc()
    o = []
    AH = 552
    o.append(f'<rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{AH - 1}" rx="18" fill="url(#bg)"/>')
    o.append('<g clip-path="url(#card)">')
    o.append(f'<rect width="{W}" height="{AH}" fill="url(#dots)"/><rect width="{W}" height="{AH}" fill="url(#gC)"/><rect width="{W}" height="{AH}" fill="url(#gM)"/>')

    total = sum(len(t) for _, _, t in ARSENAL)
    TL, TR = 42, W - 42
    o.append(f'<g transform="translate({TL},30)"><rect x="0" y="0" width="12" height="12" rx="2" fill="none" stroke="{CY}" stroke-width="1.4"/>'
             f'<rect x="3.5" y="3.5" width="5" height="5" fill="{CY}"/></g>')
    o.append(d.t("HMono", TL + 22, 41, 12.5, "LOADOUT", MUTED, 3))
    o.append(d.t("HMono", TL + 22 + width("HMono", "LOADOUT", 12.5, 3) + 12, 41, 12.5, "/  EQUIPPED TECH", DIM, 3))
    o.append(d.t("HMono", TR, 41, 12.5, "SLOTS EQUIPPED", MUTED, 3, "end"))
    o.append(d.t("HMono", TR - width("HMono", "SLOTS EQUIPPED", 12.5, 3) - 10, 41, 13.5, f"{total}", CY, 2, "end"))
    o.append(f'<rect x="{TL}" y="60" width="{TR - TL}" height="1" fill="url(#hair)"/>')

    px0, gap = 24, 16
    pw = (W - 2 * px0 - 2 * gap) / 3
    ph = 214
    slot = 0
    for idx, (title, col, tools) in enumerate(ARSENAL):
        c, rw = idx % 3, idx // 3
        x0 = px0 + c * (pw + gap)
        y0 = 80 + rw * (ph + gap)
        o.append(f'<rect x="{x0:.1f}" y="{y0}" width="{pw:.1f}" height="{ph}" rx="12" fill="#0A1020" fill-opacity=".86" stroke="#1D2A44"/>')
        o.append(f'<rect x="{x0 + 18:.1f}" y="{y0}" width="{pw - 36:.1f}" height="1.5" fill="{col}" opacity=".7"/>')
        for qx, qy, dx, dy in ((x0, y0, 1, 1), (x0 + pw, y0, -1, 1)):
            o.append(f'<path d="M{qx + dx * 2:.1f} {qy + dy * 12} V{qy + dy * 2} H{qx + dx * 12:.1f}" fill="none" stroke="{col}" stroke-width="1.5" opacity=".8"/>')
        o.append(f'<rect x="{x0 + 14:.1f}" y="{y0 + 21}" width="4" height="14" rx="1" fill="{col}"/>')
        o.append(d.t("HMono", x0 + 26, y0 + 33, 13.5, title, INK, 3))
        o.append(d.t("HMono", x0 + pw - 14, y0 + 33, 12.5, f"{len(tools):02d}", col, 1.5, "end"))
        o.append(f'<rect x="{x0 + 14:.1f}" y="{y0 + 48}" width="{pw - 28:.1f}" height="1" fill="#1D2A44"/>')

        inner = pw - 28
        cw, chh, cg = (inner - 8) / 2, 44, 8
        for i, (key, name) in enumerate(tools):
            cx = x0 + 14 + (i % 2) * (cw + 8)
            cy = y0 + 62 + (i // 2) * (chh + cg)
            icon, icol = tool_icon(d, key, cx + 10, cy + 10, 24)
            o.append(f'<rect x="{cx:.1f}" y="{cy}" width="44" height="44" rx="10" fill="#0D1528" stroke="#22324F"/>')
            o.append(f'<rect class="eq" x="{cx:.1f}" y="{cy}" width="44" height="44" rx="10" fill="none" stroke="{col}" stroke-width="1.5" style="animation-delay:{slot * 0.11:.2f}s"/>')
            o.append(icon)
            nsize = 15
            while width("HExo", name, nsize, 0.3) > cw - 57 and nsize > 14:
                nsize -= 0.5
            assert width("HExo", name, nsize, 0.3) <= cw - 56, name
            o.append(d.t("HExo", cx + 55, cy + 27.5, nsize, name, "#DCE6F5", 0.3))
            slot += 1

    o.append(f'<rect class="sweep" x="-200" y="0" width="160" height="{AH}" fill="url(#sweepG)"/>')
    o.append('</g>')
    o.append(f'<rect x="{CX0 + .5}" y="1" width="{CX1 - CX0 - 1}" height="{AH - 2}" rx="17.5" fill="none" stroke="#1C2740"/>')
    o.append(f'<rect x="{CX0 + 40}" y="0.5" width="{CX1 - CX0 - 80}" height="1.5" fill="url(#hairC)"/>')

    cyc = slot * 0.11 + 2.5
    css = d.css() + f"""
.eq{{animation:eq {cyc:.2f}s ease-out infinite;opacity:0}}
.sweep{{animation:sweep 12s ease-in-out infinite}}
@keyframes eq{{0%{{opacity:0}}4%{{opacity:.9}}18%,100%{{opacity:0}}}}
@keyframes sweep{{0%{{transform:translateX(0) skewX(-16deg)}}35%,100%{{transform:translateX(1500px) skewX(-16deg)}}}}
{REDUCED}"""
    defs = f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#070A14"/><stop offset=".6" stop-color="#0B0A1C"/><stop offset="1" stop-color="#06070E"/></linearGradient>
<radialGradient id="gC" cx=".15" cy=".2" r=".5"><stop offset="0" stop-color="{CY}" stop-opacity=".10"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></radialGradient>
<radialGradient id="gM" cx=".9" cy=".95" r=".5"><stop offset="0" stop-color="{MG}" stop-opacity=".08"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="#9DB8FF" fill-opacity=".08"/></pattern>
<linearGradient id="hair" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".3" stop-color="{CY}" stop-opacity=".35"/><stop offset=".7" stop-color="{MG}" stop-opacity=".35"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="hairC" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".5" stop-color="{CY}" stop-opacity=".9"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="sweepG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="card"><rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{AH - 1}" rx="18"/></clipPath>
<style><![CDATA[
{css}
]]></style>
</defs>"""
    names = "; ".join(f"{t.title()}: " + ", ".join(n for _, n in tools) for t, _, tools in ARSENAL)
    alt = esc_attr(f"Tech arsenal. {names}")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{AH}" viewBox="0 0 {W} {AH}" role="img" aria-label="{alt}">\n'
           f'<title>{alt}</title>\n{defs}\n' + "\n".join(o) + "\n</svg>\n")
    open(os.path.join(ROOT, "assets", "arsenal.svg"), "w", encoding="utf-8").write(svg)
    return alt


def esc_attr(s):
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


# ---------------------------------------------------------------- featured projects
QUESTS = [
    {"slug": "throw-food-for-anime", "repo": "Throw-Food-for-Anime", "num": "01", "tag": "ROBLOX GAME", "accent": "#FF9F43",
     "title": "Throw Food for Anime",
     "desc": "Hurl food down a lane of anime worlds. Whoever it lures joins your squad and earns for you: the further you throw, the rarer the hero.",
     "chips": ["ROBLOX", "LUAU", "ROJO", "KNIT"], "status": "PUBLISHED · PRIVATE BETA", "status_col": "#FF9F43", "cta": "VIEW REPO"},
    {"slug": "ae-workbench", "repo": "ae-workbench", "num": "02", "tag": "AFTER EFFECTS PANEL", "accent": "#9D8CFF",
     "title": "AE Workbench",
     "desc": "My After Effects editing panel: 100+ one-click tools, preset libraries with live previews, beat markers, a local subject matte and a system monitor. Works fully offline.",
     "chips": ["CEP", "JAVASCRIPT", "PYTHON", "FFMPEG"], "status": "IN DAILY USE", "status_col": "#3DFF7A", "cta": "VIEW REPO"},
    {"slug": "satya", "repo": "Satya-IPL", "num": "03", "tag": "HACKATHON · FINTECH", "accent": "#3DD68C",
     "title": "Satya",
     "desc": "Checks every supplier bill before you pay it: lines up purchase orders, goods receipts, invoices, payments and GST records, then shows what's wrong and the proof.",
     "chips": ["NEXT.JS", "NODE", "FASTAPI", "NEO4J", "MONGODB"], "status": "LIVE DEMO", "status_col": "#3DD68C", "cta": "VIEW REPO"},
]
QUEST_FAMS = ("HExo", "HExoB", "HMono", "HOrbB", "HOrb")


def quests():
    import base64, importlib.util
    spec = importlib.util.spec_from_file_location("questcard", os.path.join(os.path.dirname(os.path.abspath(__file__)), "questcard.py"))
    qc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(qc)
    os.makedirs(os.path.join(ROOT, "assets", "quests"), exist_ok=True)
    for q in QUESTS:
        p = dict(q)
        img = open(os.path.join(ROOT, "assets", "thumbs", q["slug"] + ".jpg"), "rb").read()
        p["thumb"] = "data:image/jpeg;base64," + base64.b64encode(img).decode()
        d = Doc()
        for fam in QUEST_FAMS:
            d.used[fam].update("…")
        d.used["HMono"].update(p["tag"] + p["status"] + p["cta"] + "".join(p["chips"]))
        d.used["HOrbB"].update(p["num"])
        d.used["HExoB"].update(p["title"].upper())
        d.used["HExo"].update(p["desc"])
        svg = qc.frame(qc.body(p, width), d.css(), p["accent"], f'{p["title"]}: {p["desc"]}')
        open(os.path.join(ROOT, "assets", "quests", q["slug"] + ".svg"), "w", encoding="utf-8").write(svg)
    # template for the auto-updating 4th card: fonts for any ASCII text, body filled by gen-header.py
    d = Doc()
    svg = qc.frame("{{BODY}}", d.css({fam: ASCII for fam in QUEST_FAMS}), CY, "{{ALT}}")
    open(os.path.join(ROOT, "assets", "quests", "latest.tpl.svg"), "w", encoding="utf-8").write(svg)


# ---------------------------------------------------------------- achievements
GOLD = "#FFD23F"
TROPHIES = [
    {"slug": "ipl-2026", "photo": "ipl-2026.jpg", "place": "1ST PLACE", "date": "OCT 2026",
     "title": "Innovation Pitch League 2026", "org": "IET ON CAMPUS · SIES GST",
     "project": "Satya", "desc": "An evidence-led workspace that reconciles purchase orders, invoices, delivery receipts and payments that disagree, and shows the proof.",
     "chips": [("6-HOUR", GOLD), ("FINTECH", "#3DD68C")], "team": "TEAM KKR", "featured": "03"},
    {"slug": "enigma-5", "photo": "enigma-5.jpg", "place": "1ST PLACE", "date": "SEP 2026",
     "title": "Enigma 5.0 National Hackathon", "org": "CSI · SIES GST",
     "project": "Arth Saathi", "desc": "A federated-learning platform where banks train fraud and risk models together while raw customer data never leaves each bank.",
     "chips": [("NATIONAL LEVEL", GOLD), ("FINTECH", "#3DD68C")], "team": "TEAM CYBERPOOKIES"},
    {"slug": "codecrafters-3", "photo": "codecrafters-3.jpg", "place": "1ST PLACE", "date": "APR 2026",
     "title": "CodeCrafters 3.0", "org": "CODING CLUB · SCOE",
     "project": "Flow Guardian", "desc": "An offline-first tool that reads webcam, keyboard and app activity on-device to detect focus, confusion and fatigue in real time.",
     "chips": [("24-HOUR", GOLD), ("AI / ML", MG)], "team": "TEAM OM SAI MITRA MANDAL"},
]
TROPHY_ICON = "M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4zM7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4"


def trophies():
    import base64
    TW, TCH = 400, 600
    X0, X1, PAD = 6, 394, 22
    PH = 260
    inner = X1 - X0 - 2 * PAD
    xl = X0 + PAD

    def wrap_lines(fam, text, size, ls, maxw, nmax):
        lines = [""]
        for w in text.split():
            trial = (lines[-1] + " " + w).strip()
            if width(fam, trial, size, ls) <= maxw or not lines[-1]:
                lines[-1] = trial
            else:
                lines.append(w)
        assert len(lines) <= nmax, (text, lines)
        return lines

    for tr in TROPHIES:
        d = Doc()
        o = []
        img = base64.b64encode(open(os.path.join(ROOT, "assets", "trophies", tr["photo"]), "rb").read()).decode()
        o.append(f'<rect x="{X0}" y="0.5" width="{X1 - X0}" height="{TCH - 1}" rx="16" fill="#0A1020"/>')
        o.append('<g clip-path="url(#ph)">'
                 f'<image href="data:image/jpeg;base64,{img}" x="{X0}" y="0.5" width="{X1 - X0}" height="{PH}" preserveAspectRatio="xMidYMid slice"/>'
                 f'<rect x="{X0}" y="{PH - 110}" width="{X1 - X0}" height="110" fill="url(#fade)"/>'
                 f'<rect class="shine" x="{X0 - 140}" y="0" width="120" height="{PH}" fill="url(#shineG)"/></g>')
        o.append(f'<rect x="{X0}" y="{PH}" width="{X1 - X0}" height="2" fill="url(#goldLine)"/>')

        # place badge (solid gold) + date
        pw = width("HMono", tr["place"], 12.5, 1.8) + 46
        o.append(f'<rect x="{X0 + 14}" y="14" width="{pw:.1f}" height="30" rx="8" fill="{GOLD}"/>')
        o.append(f'<g transform="translate({X0 + 24},20) scale(.75)" fill="none" stroke="#1A1300" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="{TROPHY_ICON}"/></g>')
        o.append(d.t("HMono", X0 + 46, 34, 12.5, tr["place"], "#1A1300", 1.8, extra=' font-weight="700"'))
        dw = width("HMono", tr["date"], 12, 1.6) + 22
        o.append(f'<rect x="{X1 - 14 - dw:.1f}" y="14" width="{dw:.1f}" height="30" rx="8" fill="#060914" fill-opacity=".82" stroke="#ffffff" stroke-opacity=".2"/>')
        o.append(d.t("HMono", X1 - 14 - dw / 2, 33.5, 12, tr["date"], INK, 1.6, "middle"))

        # title / organiser
        tl = wrap_lines("HExoB", tr["title"].upper(), 21, 0.8, inner, 2)
        y = PH + 42 + 26 * (2 - len(tl))   # bottom-align titles so every card's rows line up
        for line in tl:
            o.append(d.t("HExoB", xl, y, 21, line, INK, 0.8))
            y += 26
        o.append(d.t("HMono", xl, y - 2, 12.5, tr["org"], GOLD, 1.8))
        y += 20
        o.append(f'<rect x="{xl}" y="{y}" width="{inner}" height="1" fill="#1D2A44"/>')
        y += 28
        o.append(d.t("HMono", xl, y, 11.5, "BUILT", MUTED, 2.4))
        o.append(d.t("HExoB", xl + 56, y + 1, 17, tr["project"], INK, 0.4))
        if tr.get("featured"):
            fx = xl + 56 + width("HExoB", tr["project"], 17, 0.4) + 10
            lab = f"SEE PROJECT {tr['featured']}"
            fw = width("HMono", lab, 10.5, 1.2) + 16
            o.append(f'<rect x="{fx:.1f}" y="{y - 13}" width="{fw:.1f}" height="19" rx="5" fill="#3DD68C" fill-opacity=".1" stroke="#3DD68C" stroke-opacity=".45"/>')
            o.append(d.t("HMono", fx + 8, y + 0.5, 10.5, lab, "#3DD68C", 1.2))
        y += 26
        for line in wrap_lines("HExo", tr["desc"], 14.5, 0.2, inner, 4):
            o.append(d.t("HExo", xl, y, 14.5, line, "#9AA9C2", 0.2))
            y += 21

        cy = TCH - 104
        x = xl
        for c, col in tr["chips"]:
            cw = width("HMono", c, 12, 1.2) + 20
            o.append(f'<rect x="{x:.1f}" y="{cy}" width="{cw:.1f}" height="26" rx="6" fill="{col}" fill-opacity=".09" stroke="{col}" stroke-opacity=".42"/>')
            o.append(d.t("HMono", x + 10, cy + 17.5, 12, c, "#D3DEEF", 1.2))
            x += cw + 8
        assert x <= xl + inner + 8, tr["chips"]

        fy = TCH - 50
        o.append(f'<rect x="{xl}" y="{fy - 22}" width="{inner}" height="1" fill="#1D2A44"/>')
        o.append(f'<g transform="translate({xl},{fy}) scale(.68)" fill="none" stroke="{MUTED}" stroke-width="2" stroke-linecap="round"><circle cx="9" cy="7" r="4"/><path d="M2 21v-2a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v2M16 3.1a4 4 0 0 1 0 7.8M22 21v-2a5 5 0 0 0-3-4.6"/></g>')
        team = tr["team"]
        cta = "VIEW POST"
        room = inner - 22 - width("HMono", cta, 12, 1.6) - 40
        size = 12
        while width("HMono", team, size, 1.2) > room and size > 10.5:
            size -= 0.5
        assert width("HMono", team, size, 1.2) <= room, team
        o.append(d.t("HMono", xl + 22, fy + 12.5, size, team, MUTED, 1.2))
        o.append(d.t("HMono", xl + inner - 20, fy + 12.5, 12, cta, GOLD, 1.6, "end"))
        o.append(f'<g transform="translate({xl + inner - 12},{fy + 2})" fill="none" stroke="{GOLD}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M1 10 L11 0 M4 0 H11 V7"/></g>')
        o.append(f'<rect x="{X0 + .5}" y="1" width="{X1 - X0 - 1}" height="{TCH - 2}" rx="15.5" fill="none" stroke="#2A2A1C"/>')
        o.append(f'<rect x="{X0 + 30}" y="0.5" width="{X1 - X0 - 60}" height="1.5" fill="url(#goldLine)"/>')

        css = d.css() + f"""
.shine{{animation:shine 6s ease-in-out infinite}}
@keyframes shine{{0%,55%{{transform:translateX(0) skewX(-18deg)}}85%,100%{{transform:translateX(560px) skewX(-18deg)}}}}
{REDUCED}"""
        defs = f"""<defs>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A1020" stop-opacity="0"/><stop offset="1" stop-color="#0A1020" stop-opacity=".9"/></linearGradient>
<linearGradient id="goldLine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{GOLD}" stop-opacity="0"/><stop offset=".5" stop-color="{GOLD}"/><stop offset="1" stop-color="#FF9F43" stop-opacity="0"/></linearGradient>
<linearGradient id="shineG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#FFF4C2" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="ph"><path d="M{X0} {PH} V16 Q{X0} 0.5 {X0 + 16} 0.5 H{X1 - 16} Q{X1} 0.5 {X1} 16 V{PH} Z"/></clipPath>
<style><![CDATA[
{css}
]]></style>
</defs>"""
        alt = f'{tr["place"].title()}, {tr["title"]} ({tr["org"].title()}, {tr["date"].title()}): built {tr["project"]}. {tr["desc"]}'
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{TW}" height="{TCH}" viewBox="0 0 {TW} {TCH}" role="img" aria-label="{esc_attr(alt)}">\n'
               f'<title>{esc_attr(alt)}</title>\n{defs}\n' + "\n".join(o) + "\n</svg>\n")
        open(os.path.join(ROOT, "assets", "trophies", tr["slug"] + ".svg"), "w", encoding="utf-8").write(svg)


# ---------------------------------------------------------------- telemetry (template; gen-telemetry.py draws the body)
TEL_W, TEL_H = 1200, 470
TEL_FAMS = ("HMono", "HOrbB", "HExo", "HExoB")


def telemetry_tpl():
    d = Doc()
    css = d.css({fam: ASCII for fam in TEL_FAMS}) + f"""
.pulse{{animation:pulse 2.2s ease-in-out infinite}}
.grow{{animation:grow .9s cubic-bezier(.2,.8,.2,1) both;transform-box:fill-box;transform-origin:50% 100%}}
.fillx{{animation:fillx 1s cubic-bezier(.2,.8,.2,1) both;transform-box:fill-box;transform-origin:0 50%}}
.sweep{{animation:sweep 12s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
@keyframes grow{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
@keyframes fillx{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@keyframes sweep{{0%{{transform:translateX(0) skewX(-16deg)}}35%,100%{{transform:translateX(1500px) skewX(-16deg)}}}}
.fl{{transform-box:fill-box;transform-origin:50% 100%}}
.fl1{{animation:fl1 1.3s ease-in-out infinite}} .fl2{{animation:fl2 .9s ease-in-out infinite}} .fl3{{animation:fl3 .7s ease-in-out infinite}}
.fireGlow{{animation:fireGlow 1.6s ease-in-out infinite}}
.heat{{animation:heat 2.4s ease-in-out infinite}}
.ember{{animation:ember linear infinite;opacity:0}}
@keyframes fl1{{0%,100%{{transform:scale(1,1) skewX(0)}}30%{{transform:scale(1.04,1.1) skewX(-3deg)}}60%{{transform:scale(.97,.95) skewX(2deg)}}}}
@keyframes fl2{{0%,100%{{transform:scale(1,1) skewX(0)}}40%{{transform:scale(.94,1.12) skewX(4deg)}}70%{{transform:scale(1.03,.92) skewX(-2deg)}}}}
@keyframes fl3{{0%,100%{{transform:scale(1,1)}}50%{{transform:scale(.9,1.16)}}}}
@keyframes fireGlow{{0%,100%{{opacity:.75}}35%{{opacity:1}}60%{{opacity:.6}}80%{{opacity:.9}}}}
@keyframes heat{{0%,100%{{opacity:.9}}50%{{opacity:1}}}}
@keyframes ember{{0%{{transform:translate(0,0);opacity:0}}12%{{opacity:1}}100%{{transform:translate(var(--dx),-70px);opacity:0}}}}
{REDUCED}"""
    defs = f"""<defs>
<linearGradient id="fireText" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF3B0"/><stop offset=".45" stop-color="#FFB627"/><stop offset="1" stop-color="#FF4D1C"/></linearGradient>
<linearGradient id="flOuter" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#FF2A00"/><stop offset=".6" stop-color="#FF5A1F"/><stop offset="1" stop-color="#FF8A3D" stop-opacity=".2"/></linearGradient>
<linearGradient id="flMid" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#FF7A00"/><stop offset="1" stop-color="#FFB627" stop-opacity=".5"/></linearGradient>
<linearGradient id="flCore" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".5" stop-color="#FFF3B0"/><stop offset="1" stop-color="#FFD23F" stop-opacity=".6"/></linearGradient>
<radialGradient id="fireBed" cx=".82" cy="1" r=".75"><stop offset="0" stop-color="#FF5A1F" stop-opacity=".42"/><stop offset=".55" stop-color="#FF2A00" stop-opacity=".12"/><stop offset="1" stop-color="#FF2A00" stop-opacity="0"/></radialGradient>
<filter id="flameBlur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<linearGradient id="bg" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#070A14"/><stop offset=".6" stop-color="#0B0A1C"/><stop offset="1" stop-color="#06070E"/></linearGradient>
<radialGradient id="gC" cx=".2" cy=".15" r=".5"><stop offset="0" stop-color="{CY}" stop-opacity=".10"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></radialGradient>
<radialGradient id="gM" cx=".9" cy=".95" r=".5"><stop offset="0" stop-color="{MG}" stop-opacity=".08"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="#9DB8FF" fill-opacity=".08"/></pattern>
<linearGradient id="hair" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".3" stop-color="{CY}" stop-opacity=".35"/><stop offset=".7" stop-color="{MG}" stop-opacity=".35"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="hairC" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".5" stop-color="{CY}" stop-opacity=".9"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="bar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2E8FB8"/><stop offset="1" stop-color="#173452"/></linearGradient>
<linearGradient id="barHi" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}"/><stop offset="1" stop-color="#0A7A8C"/></linearGradient>
<linearGradient id="barNow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{MG}"/><stop offset="1" stop-color="#7A1577"/></linearGradient>
<linearGradient id="sweepG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="card"><rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{TEL_H - 1}" rx="18"/></clipPath>
<style><![CDATA[
{css}
]]></style>
</defs>"""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{TEL_W}" height="{TEL_H}" viewBox="0 0 {TEL_W} {TEL_H}" role="img" aria-label="{{{{ALT}}}}">\n'
           f'<title>{{{{ALT}}}}</title>\n{defs}\n{{{{BODY}}}}\n</svg>\n')
    open(os.path.join(ROOT, "assets", "telemetry.tpl.svg"), "w", encoding="utf-8").write(svg)


# ---------------------------------------------------------------- snake game screen (template; wrap-snake.py fills it)
SNK_W, SNK_H = 1200, 452


def snake_tpl():
    d = Doc()
    css = d.css({fam: ASCII for fam in ("HMono", "HOrbB", "HExoB")}) + f"""
.pulse{{animation:pulse 2.2s ease-in-out infinite}}
.blink{{animation:blink 1.1s steps(1) infinite}}
.crt{{animation:crt 5s linear infinite}}
.sweep{{animation:sweep 12s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes crt{{0%{{transform:translateY(-40px)}}100%{{transform:translateY(320px)}}}}
@keyframes sweep{{0%{{transform:translateX(0) skewX(-16deg)}}35%,100%{{transform:translateX(1500px) skewX(-16deg)}}}}
{REDUCED}"""
    defs = f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#070A14"/><stop offset=".6" stop-color="#0B0A1C"/><stop offset="1" stop-color="#06070E"/></linearGradient>
<radialGradient id="gC" cx=".15" cy=".1" r=".5"><stop offset="0" stop-color="{CY}" stop-opacity=".10"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></radialGradient>
<radialGradient id="gM" cx=".9" cy=".95" r=".5"><stop offset="0" stop-color="{MG}" stop-opacity=".08"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="#9DB8FF" fill-opacity=".08"/></pattern>
<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".14"/></pattern>
<radialGradient id="screenGlow" cx=".5" cy=".5" r=".7"><stop offset="0" stop-color="{CY}" stop-opacity=".06"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<linearGradient id="crtBeam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset="1" stop-color="{CY}" stop-opacity=".07"/></linearGradient>
<linearGradient id="hair" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".3" stop-color="{CY}" stop-opacity=".35"/><stop offset=".7" stop-color="{MG}" stop-opacity=".35"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="hairC" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".5" stop-color="{CY}" stop-opacity=".9"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="sweepG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="glowF" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="5"/></filter>
<clipPath id="card"><rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{SNK_H - 1}" rx="18"/></clipPath>
<style><![CDATA[
{css}
]]></style>
</defs>"""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SNK_W}" height="{SNK_H}" viewBox="0 0 {SNK_W} {SNK_H}" role="img" aria-label="{{{{ALT}}}}">\n'
           f'<title>{{{{ALT}}}}</title>\n{defs}\n{{{{BODY}}}}\n</svg>\n')
    open(os.path.join(ROOT, "assets", "snake.tpl.svg"), "w", encoding="utf-8").write(svg)


# ---------------------------------------------------------------- contact
def _card_defs(h, extra=""):
    return f"""<linearGradient id="bg" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#070A14"/><stop offset=".6" stop-color="#0B0A1C"/><stop offset="1" stop-color="#06070E"/></linearGradient>
<radialGradient id="gC" cx=".15" cy=".2" r=".5"><stop offset="0" stop-color="{CY}" stop-opacity=".11"/><stop offset="1" stop-color="{CY}" stop-opacity="0"/></radialGradient>
<radialGradient id="gM" cx=".9" cy=".95" r=".5"><stop offset="0" stop-color="{MG}" stop-opacity=".09"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="#9DB8FF" fill-opacity=".08"/></pattern>
<linearGradient id="hair" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".3" stop-color="{CY}" stop-opacity=".35"/><stop offset=".7" stop-color="{MG}" stop-opacity=".35"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="hairC" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}" stop-opacity="0"/><stop offset=".5" stop-color="{CY}" stop-opacity=".9"/><stop offset="1" stop-color="{MG}" stop-opacity="0"/></linearGradient>
<linearGradient id="nameFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#C8F6FF"/><stop offset="1" stop-color="#3FD8FF"/></linearGradient>
<linearGradient id="magFill" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FF7BF8"/><stop offset="1" stop-color="{MG}"/></linearGradient>
<linearGradient id="sweepG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="bloom" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="8"/></filter>
<clipPath id="card"><rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{h - 1}" rx="18"/></clipPath>{extra}"""


def _wrap(o, h, d, css_extra, alt, extra_defs=""):
    css = d.css() + css_extra + f"\n.pulse{{animation:pulse 2.2s ease-in-out infinite}}\n.blink{{animation:blink 1.1s steps(1) infinite}}\n.sweep{{animation:sweep 12s ease-in-out infinite}}\n@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}\n@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}\n@keyframes sweep{{0%{{transform:translateX(0) skewX(-16deg)}}35%,100%{{transform:translateX(1500px) skewX(-16deg)}}}}\n{REDUCED}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-label="{esc_attr(alt)}">\n'
            f'<title>{esc_attr(alt)}</title>\n<defs>{_card_defs(h, extra_defs)}\n<style><![CDATA[\n{css}\n]]></style></defs>\n' + "\n".join(o) + "\n</svg>\n")


def _frame_open(h):
    return [f'<rect x="{CX0}" y="0.5" width="{CX1 - CX0}" height="{h - 1}" rx="18" fill="url(#bg)"/>', '<g clip-path="url(#card)">',
            f'<rect width="{W}" height="{h}" fill="url(#dots)"/><rect width="{W}" height="{h}" fill="url(#gC)"/><rect width="{W}" height="{h}" fill="url(#gM)"/>']


def _frame_close(h):
    return [f'<rect class="sweep" x="-200" y="0" width="160" height="{h}" fill="url(#sweepG)"/>', '</g>',
            f'<rect x="{CX0 + .5}" y="1" width="{CX1 - CX0 - 1}" height="{h - 2}" rx="17.5" fill="none" stroke="#1C2740"/>',
            f'<rect x="{CX0 + 40}" y="0.5" width="{CX1 - CX0 - 80}" height="1.5" fill="url(#hairC)"/>']


def contact():
    d = Doc()
    h = 352
    o = _frame_open(h)
    TL, TR = 42, W - 42
    o.append(f'<g transform="translate({TL},30)" fill="none" stroke="{CY}" stroke-width="1.5" stroke-linecap="round"><circle cx="4" cy="4" r="3"/><circle cx="11" cy="4" r="3"/><path d="M-1 13 C0 9 8 9 8 13 M6 13 C7 9 15 9 16 13"/></g>')
    o.append(d.t("HMono", TL + 26, 41, 12.5, "CO-OP LOBBY", MUTED, 3))
    o.append(d.t("HMono", TL + 26 + width("HMono", "CO-OP LOBBY", 12.5, 3) + 12, 41, 12.5, "/  OPEN FOR PLAYERS", DIM, 3))
    o.append(d.t("HMono", TR, 41, 12.5, "ACCEPTING INVITES", GR, 3, "end"))
    o.append(f'<circle class="pulse" cx="{TR - width("HMono", "ACCEPTING INVITES", 12.5, 3) - 12:.1f}" cy="37" r="3.6" fill="{GR}"/>')
    o.append(f'<rect x="{TL}" y="60" width="{TR - TL}" height="1" fill="url(#hair)"/>')

    # left: headline + pitch + where/when
    L0 = 64
    o.append(f'<rect x="{L0}" y="99" width="18" height="2" fill="{MG}"/>')
    o.append(d.t("HMono", L0 + 28, 104, 13.5, "PLAYER 2 · JOIN THE PARTY", MG, 4))
    for txt, y, fill in (("LET'S BUILD", 160, "url(#nameFill)"), ("SOMETHING PLAYABLE", 214, "url(#magFill)")):
        size = 46
        while width("HOrb", txt, size, 3) > 640:
            size -= 1
        d.used["HOrb"].update(txt)
        o.append(f'<text class="HOrb" x="{L0}" y="{y}" font-size="{size}" letter-spacing="3" fill="{CY if y == 160 else MG}" opacity=".45" filter="url(#bloom)">{txt.replace("&", "&amp;")}</text>')
        o.append(f'<text class="HOrb" x="{L0}" y="{y}" font-size="{size}" letter-spacing="3" fill="{fill}">{txt.replace("&", "&amp;")}</text>')
    pitch = ["Open to game development roles, full-stack contracts,", "hackathon teams and collaborations."]
    for i, line in enumerate(pitch):
        o.append(d.t("HExo", L0, 252 + i * 25, 17.5, line, "#B7CCEA", 0.3))
    # info line
    iy = 318
    o.append(f'<g transform="translate({L0},{iy - 12})" fill="none" stroke="{CY}" stroke-width="1.4"><path d="M7 1 a5 5 0 0 1 5 5 c0 4 -5 9 -5 9 s-5 -5 -5 -9 a5 5 0 0 1 5 -5z"/><circle cx="7" cy="6" r="1.6"/></g>')
    o.append(d.t("HMono", L0 + 22, iy, 12.5, "NAVI MUMBAI, INDIA", MUTED, 2))
    x2 = L0 + 22 + width("HMono", "NAVI MUMBAI, INDIA", 12.5, 2) + 22
    o.append(f'<g transform="translate({x2},{iy - 12})" fill="none" stroke="{CY}" stroke-width="1.4"><circle cx="7" cy="7" r="6"/><path d="M7 3.5 V7 L9.5 8.5" stroke-linecap="round"/></g>')
    o.append(d.t("HMono", x2 + 22, iy, 12.5, "IST · UTC+5:30", MUTED, 2))

    # right: party slots
    px0, py0, pw, ph = 772, 84, 364, 248
    o.append(f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" rx="14" fill="#0A1020" fill-opacity=".88" stroke="#1D2A44"/>')
    o.append(f'<rect x="{px0 + 20}" y="{py0}" width="{pw - 40}" height="1.5" fill="url(#hairC)"/>')
    for qx, qy, dx, dy in ((px0, py0, 1, 1), (px0 + pw, py0, -1, 1), (px0, py0 + ph, 1, -1), (px0 + pw, py0 + ph, -1, -1)):
        o.append(f'<path d="M{qx + dx * 2} {qy + dy * 16} V{qy + dy * 2} H{qx + dx * 16}" fill="none" stroke="{CY}" stroke-width="1.5" opacity=".7"/>')
    o.append(d.t("HMono", px0 + 24, py0 + 33, 12.5, "PARTY SLOTS", MUTED, 2.6))
    o.append(d.t("HMono", px0 + pw - 24, py0 + 33, 12.5, "4 OPEN", GR, 2, "end"))
    o.append(f'<rect x="{px0 + 24}" y="{py0 + 48}" width="{pw - 48}" height="1" fill="#1D2A44"/>')
    slots = [("GAME DEV ROLES", CY, '<path d="M4 8 h16 a4 4 0 0 1 4 4 l1 5 a2.5 2.5 0 0 1 -4.3 2 L18 16 H6 l-2.7 3 A2.5 2.5 0 0 1 -1 17 l1 -5 a4 4 0 0 1 4 -4z M7 11 v4 M5 13 h4" transform="scale(.75) translate(2,0)"/>'),
             ("FULL-STACK CONTRACTS", MG, '<path d="M6 4 L1 10 L6 16 M14 4 L19 10 L14 16 M11 2 L9 18" transform="translate(-1,0)"/>'),
             ("HACKATHON TEAMS", YL, '<path d="M5 17h8M9 13v4M5 2h8v4a4 4 0 0 1-8 0V2zM5 3.5H2a2.5 2.5 0 0 0 3 3.5M13 3.5h3a2.5 2.5 0 0 1-3 3.5"/>'),
             ("COLLABORATIONS", GR, '<circle cx="6" cy="6" r="3"/><circle cx="13" cy="6" r="3"/><path d="M0.5 17 c0-4 3-6 5.5-6 s5.5 2 5.5 6 M9 11.3 c1-.2 2.5-.3 4 -.3 2.5 0 5.5 2 5.5 6"/>')]
    for i, (lab, col, icon) in enumerate(slots):
        sy = py0 + 66 + i * 44
        o.append(f'<rect x="{px0 + 24}" y="{sy}" width="{pw - 48}" height="36" rx="9" fill="{col}" fill-opacity=".06" stroke="{col}" stroke-opacity=".3"/>')
        o.append(f'<g transform="translate({px0 + 38},{sy + 9})" fill="none" stroke="{col}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{icon}</g>')
        o.append(d.t("HExoB", px0 + 70, sy + 23.5, 15, lab, "#DCE6F5", 0.8))
        o.append(d.t("HMono", px0 + pw - 40, sy + 23, 11.5, "OPEN", col, 2, "end"))
        o.append(f'<circle class="pulse" cx="{px0 + pw - 40 - width("HMono", "OPEN", 11.5, 2) - 10:.1f}" cy="{sy + 18.5}" r="3" fill="{col}" style="animation-delay:-{i * .4:.1f}s"/>')
    o += _frame_close(h)
    svg = _wrap(o, h, d, "", "Contact: open to game development roles, full-stack contracts, hackathon teams and collaborations. Based in Navi Mumbai, India (IST).")
    open(os.path.join(ROOT, "assets", "contact.svg"), "w", encoding="utf-8").write(svg)


# ---------------------------------------------------------------- social buttons
BRANDS = {
    "linkedin": ("LINKEDIN", "CONNECT", CY, "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"),
    "email": ("EMAIL", "SAY HELLO", MG, "M24 5.457v13.909c0 .904-.732 1.636-1.636 1.636h-3.819V11.73L12 16.64l-6.545-4.91v9.273H1.636A1.636 1.636 0 0 1 0 19.366V5.457c0-2.023 2.309-3.178 3.927-1.964L5.455 4.64 12 9.548l6.545-4.91 1.528-1.145C21.69 2.28 24 3.434 24 5.457z"),
    "portfolio": ("PORTFOLIO", "VIEW WORK", YL, "M12 0C5.373 0 0 5.373 0 12s5.373 12 12 12 12-5.373 12-12S18.627 0 12 0zm7.93 7h-3.17a15.6 15.6 0 0 0-1.38-4.3A10.04 10.04 0 0 1 19.93 7zM12 2.04c.83 1.2 1.48 2.9 1.82 4.96h-3.64C10.52 4.94 11.17 3.24 12 2.04zM2.26 14a10.1 10.1 0 0 1 0-4h3.5a17 17 0 0 0 0 4h-3.5zm.81 3h3.17c.3 1.6.77 3.07 1.38 4.3A10.04 10.04 0 0 1 3.07 17zm3.17-10H3.07a10.04 10.04 0 0 1 4.55-4.3C7.01 3.93 6.54 5.4 6.24 7zM12 21.96c-.83-1.2-1.48-2.9-1.82-4.96h3.64c-.34 2.06-.99 3.76-1.82 4.96zM14.18 14H9.82a14.9 14.9 0 0 1 0-4h4.36a14.9 14.9 0 0 1 0 4zm.2 7.3c.61-1.23 1.08-2.7 1.38-4.3h3.17a10.04 10.04 0 0 1-4.55 4.3zM18.24 14a17 17 0 0 0 0-4h3.5a10.1 10.1 0 0 1 0 4h-3.5z"),
    "youtube": ("YOUTUBE", "WATCH", "#FF4D6D", "M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"),
}


def social(key):
    label, sub, col, icon = BRANDS[key]
    d = Doc()
    bw, bh = 300, 64
    x0, x1 = 6, bw - 6   # 12px gutter between neighbours, 6px to the row edge = header card edge
    o = [f'<rect x="{x0 + .5}" y="8.5" width="{x1 - x0 - 1}" height="47" rx="11" fill="#0A0F1E" stroke="#1D2A44"/>',
         f'<rect x="{x0 + 24}" y="8" width="{x1 - x0 - 48}" height="1.5" fill="url(#e)"/>',
         f'<rect x="{x0 + 12}" y="16" width="32" height="32" rx="8" fill="{col}" fill-opacity=".1" stroke="{col}" stroke-opacity=".35"/>',
         f'<g transform="translate({x0 + 20},24) scale(.6667)" fill="{col}"><path d="{icon}"/></g>',
         d.t("HExo", x0 + 58, 30, 14, label, INK, 2.6),
         d.t("HMono", x0 + 58, 45.5, 10, sub, MUTED, 2.2),
         f'<g class="arr" transform="translate({x1 - 30},26)" fill="none" stroke="{col}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
         f'<path d="M2 10 L10 2 M4 2 H10 V8"/></g>']
    css = d.css() + "\n.arr{animation:nudge 3s ease-in-out infinite}@keyframes nudge{0%,70%,100%{transform:translate(" + \
        f"{x1 - 30}px,26px)}}80%{{transform:translate({x1 - 27}px,23px)}}}}\n" + REDUCED
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{bw}" height="{bh}" viewBox="0 0 {bw} {bh}" role="img" aria-label="{label.title()}">\n'
           f'<defs><linearGradient id="e" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{col}" stop-opacity="0"/>'
           f'<stop offset=".5" stop-color="{col}" stop-opacity=".8"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>'
           f'<style><![CDATA[\n{css}\n]]></style></defs>\n' + "\n".join(o) + "\n</svg>\n")
    open(os.path.join(ROOT, "assets", "ui", f"social-{key}.svg"), "w", encoding="utf-8").write(svg)


if __name__ == "__main__":
    header()
    profile()
    arsenal()
    quests()
    trophies()
    telemetry_tpl()
    snake_tpl()
    contact()
    for k in BRANDS:
        social(k)
    print("ok")
