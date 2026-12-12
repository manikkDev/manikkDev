"""Wraps the Platane/snk contribution snake into a framed game screen -> assets/snake.svg.

Usage: python wrap-snake.py <snk-output.svg>
Adds a HUD (score, best day, active days, streak), month/day labels, a legend and a
CRT overlay, and forces the theme palette onto the snake. Stdlib only (runs in CI).
Data comes from telemetry-seed.json (refreshed daily by gen-telemetry.py)."""
import datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
TPL, OUT = os.path.join(ROOT, "assets", "snake.tpl.svg"), os.path.join(ROOT, "assets", "snake.svg")
GLYPHS = json.load(open(os.path.join(HERE, "glyphs.json"), encoding="utf-8"))
CY, MG, YL, GR, OR = "#00F5FF", "#FF2BF5", "#FFD23F", "#3DFF7A", "#FF9A3D"
INK, MUTED, DIM = "#E8F1FF", "#9AA9C2", "#4C5A73"
LEVELS = ["#121A2C", "#0B3A4F", "#0B6E82", "#0FB3C7", "#00F5FF"]   # empty -> busiest day
W, H, X0, X1 = 1200, 452, 6, 1194


def width(fam, text, size, ls=0.0):
    return sum(GLYPHS.get(fam, {}).get(c, 0.6) for c in text) * size + ls * len(text)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def t(fam, x, y, size, text, fill, ls=0, anchor="start", extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text class="{fam}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" letter-spacing="{ls}" fill="{fill}"{a}{extra}>{esc(text)}</text>'


def themed(snk):
    """snk's own palette -> ours, and its root <svg> -> a nested one we can position."""
    pal = f"--cb:#ffffff06;--cs:{MG};--ce:{LEVELS[0]};" + "".join(f"--c{i}:{c};" for i, c in enumerate(LEVELS))
    snk = re.sub(r":root\{[^}]*\}", ":root{" + pal + "}", snk, count=1)
    return re.sub(r"<desc>.*?</desc>", "", snk, count=1, flags=re.S)


def main(src):
    snk = open(src, encoding="utf-8").read()
    data = json.load(open(os.path.join(HERE, "telemetry-seed.json"), encoding="utf-8"))
    vb = re.search(r'viewBox="([-\d. ]+)"', snk).group(1).split()
    vx, vy, vw, vh = (float(v) for v in vb)
    o = [f'<rect x="{X0}" y="0.5" width="{X1 - X0}" height="{H - 1}" rx="18" fill="url(#bg)"/>', '<g clip-path="url(#card)">',
         f'<rect width="{W}" height="{H}" fill="url(#dots)"/><rect width="{W}" height="{H}" fill="url(#gC)"/><rect width="{W}" height="{H}" fill="url(#gM)"/>']

    # ---- top bar
    TL, TR = 42, W - 42
    o.append(f'<g transform="translate({TL},29)" fill="none" stroke="{MG}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
             f'<path d="M1 12 H7 V6 H13 V1"/><circle cx="13" cy="1" r=".6" fill="{MG}"/></g>')
    o.append(t("HMono", TL + 24, 41, 12.5, "SNAKE.EXE", MUTED, 3))
    o.append(t("HMono", TL + 24 + width("HMono", "SNAKE.EXE", 12.5, 3) + 12, 41, 12.5, "/  EATING A YEAR OF COMMITS", DIM, 3))
    o.append(t("HMono", TR, 41, 12.5, "PLAYING", GR, 3, "end"))
    o.append(f'<circle class="pulse" cx="{TR - width("HMono", "PLAYING", 12.5, 3) - 12:.1f}" cy="37" r="3.6" fill="{GR}"/>')
    o.append(f'<rect x="{TL}" y="60" width="{TR - TL}" height="1" fill="url(#hair)"/>')

    # ---- HUD chips
    best = datetime.date.fromisoformat(data["best_date"]).strftime("%b %d").upper()
    hud = [("SCORE", f'{data["total"]:,}', CY), ("BEST DAY", f'{data["best"]} · {best}', MG),
           ("ACTIVE DAYS", f'{data["active"]}', GR), ("STREAK", f'{data["cur"]} DAYS', OR)]
    px, gap = 24, 16
    cw = (W - 2 * px - 3 * gap) / 4
    for i, (lab, val, col) in enumerate(hud):
        x = px + i * (cw + gap)
        o.append(f'<rect x="{x:.1f}" y="76" width="{cw:.1f}" height="46" rx="10" fill="#0A1020" fill-opacity=".86" stroke="#1D2A44"/>')
        o.append(f'<rect x="{x:.1f}" y="88" width="3" height="22" rx="1.5" fill="{col}"/>')
        o.append(t("HMono", x + 18, 104, 12.5, lab, MUTED, 2.4))
        o.append(t("HOrbB", x + cw - 18, 106, 19, val, col, 1.2, "end"))

    # ---- game screen
    sx0, sy0, sw, sh = 24, 138, W - 48, 296
    o.append(f'<rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}" rx="14" fill="{CY}" opacity=".18" filter="url(#glowF)"/>')
    o.append(f'<rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}" rx="14" fill="#04070D" stroke="{CY}" stroke-opacity=".38"/>')
    gx, gy = 104, 208                       # where the snake grid's top-left cell origin lands
    k = (sx0 + sw - 40 - gx) / (vw + vx - 16)  # scale so the grid fills the screen width
    nx, ny = gx + vx * k, gy + vy * k
    o.append(re.sub(r"<svg[^>]*>", f'<svg x="{nx:.2f}" y="{ny:.2f}" width="{vw * k:.2f}" height="{vh * k:.2f}" viewBox="{vx:g} {vy:g} {vw:g} {vh:g}">',
                    themed(snk), count=1))

    # month labels over the columns, weekday labels on the left
    cal = data.get("cal", [])
    last = None
    for i, week in enumerate(cal):
        m = datetime.date.fromisoformat(week[0]["d"]).strftime("%b").upper()
        if m != last and i < len(cal) - 2:
            o.append(t("HMono", gx + (2 + 16 * i) * k, gy - 30, 12, m, MUTED, 1.4))
        last = m
    for j, lab in ((1, "MON"), (3, "WED"), (5, "FRI")):
        o.append(t("HMono", gx - 14, gy + (2 + 16 * j + 10) * k, 11.5, lab, DIM, 1.2, "end"))
    o.append(t("HMono", gx - 14, gy + (144 + 10) * k, 11.5, "EATEN", DIM, 1.2, "end"))

    # legend + hint
    ly = sy0 + sh - 20
    o.append(t("HMono", sx0 + 22, ly + 4, 12, "1 CELL = 1 DAY · BRIGHTER = MORE COMMITS", DIM, 1.4))
    x = sx0 + sw - 22 - width("HMono", "MORE", 12, 1.4)
    o.append(t("HMono", x, ly + 4, 12, "MORE", MUTED, 1.4))
    x -= 10 + 5 * 18
    for i, c in enumerate(LEVELS):
        o.append(f'<rect x="{x + i * 18:.1f}" y="{ly - 8}" width="13" height="13" rx="3" fill="{c}"/>')
    o.append(t("HMono", x - 10, ly + 4, 12, "LESS", MUTED, 1.4, "end"))

    # CRT overlay on the screen only
    o.append(f'<clipPath id="screen"><rect x="{sx0 + 1}" y="{sy0 + 1}" width="{sw - 2}" height="{sh - 2}" rx="13"/></clipPath>')
    o.append(f'<g clip-path="url(#screen)" pointer-events="none"><rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}" fill="url(#scan)"/>'
             f'<rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}" fill="url(#screenGlow)"/>'
             f'<rect class="crt" x="{sx0}" y="{sy0}" width="{sw}" height="40" fill="url(#crtBeam)"/></g>')
    o.append(f'<rect class="sweep" x="-200" y="0" width="160" height="{H}" fill="url(#sweepG)"/>')
    o.append("</g>")
    o.append(f'<rect x="{X0 + .5}" y="1" width="{X1 - X0 - 1}" height="{H - 2}" rx="17.5" fill="none" stroke="#1C2740"/>')
    o.append(f'<rect x="{X0 + 40}" y="0.5" width="{X1 - X0 - 80}" height="1.5" fill="url(#hairC)"/>')
    alt = f'Contribution snake game: a snake eats a year of contributions. Score {data["total"]:,}, best day {data["best"]}, {data["active"]} active days, {data["cur"]}-day streak.'
    svg = open(TPL, encoding="utf-8").read().replace("{{BODY}}", "\n".join(o)).replace("{{ALT}}", esc(alt))
    open(OUT, "w", encoding="utf-8", newline="\n").write(svg)
    print(f"snake.svg written ({len(svg) // 1024} KB, scale {k:.3f})")


if __name__ == "__main__":
    main(sys.argv[1])
