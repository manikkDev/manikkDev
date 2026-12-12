"""Featured-project card body, shared by build-header.py (local, fontTools widths) and
gen-header.py (CI, glyphs.json widths). Stdlib only. Coordinates are in a 600-wide card."""
import hashlib

CW, CH = 600, 590
X0, X1 = 6, 594            # card edges; two cards side by side align with the header
TH = round((X1 - X0) * 9 / 16, 2)   # 16:9 thumbnail
PAD = 30
INK, MUTED, DIM = "#E8F1FF", "#9AA9C2", "#4C5A73"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def t(fam, x, y, size, text, fill, ls=0, anchor="start", extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text class="{fam}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" letter-spacing="{ls}" fill="{fill}"{a}{extra}>{esc(text)}</text>'


def fit(width, fam, text, size, ls, maxw):
    if width(fam, text, size, ls) <= maxw:
        return text
    while text and width(fam, text + "…", size, ls) > maxw:
        text = text[:-1]
    return text.rstrip(" ,·-:") + "…"


def wrap(width, fam, text, size, ls, maxw, lines_max):
    lines = [""]
    for w in text.split():
        trial = (lines[-1] + " " + w).strip()
        if width(fam, trial, size, ls) <= maxw or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(w)
    if len(lines) > lines_max:
        lines = lines[:lines_max - 1] + [" ".join(lines[lines_max - 1:])]
    return [fit(width, fam, l, size, ls, maxw) for l in lines]


def art(p):
    """Generated thumbnail for repos without one: a code-minimap over a glow, with a big monogram."""
    acc = p["accent"]
    seed = hashlib.sha1(p["title"].encode()).digest()
    o = [f'<rect x="{X0}" y="0" width="{X1 - X0}" height="{TH}" fill="#070B18"/>',
         f'<rect x="{X0}" y="0" width="{X1 - X0}" height="{TH}" fill="url(#artGlow)"/>',
         f'<rect x="{X0}" y="0" width="{X1 - X0}" height="{TH}" fill="url(#artGrid)"/>']
    cols = p.get("lang_colors") or [acc]
    y, i = 36, 0
    while y < TH - 20:
        indent = (seed[i % 20] % 4) * 18
        n = 1 + seed[(i + 3) % 20] % 3
        x = 330 + indent
        for k in range(n):
            w = 24 + seed[(i * 3 + k) % 20] % 70
            if x + w > X1 - 24:
                break
            c = cols[(i + k) % len(cols)]
            o.append(f'<rect x="{x}" y="{y}" width="{w}" height="7" rx="3.5" fill="{c}" fill-opacity="{.35 + (seed[(i + k) % 20] % 50) / 100:.2f}"/>')
            x += w + 8
        y += 17
        i += 1
    mono = "".join(w[0] for w in p["title"].split()[:2]).upper() or "?"
    o.append(f'<text class="HOrb" x="{X0 + 40}" y="{TH / 2 + 52:.1f}" font-size="150" fill="none" stroke="{acc}" stroke-width="2" opacity=".9">{esc(mono)}</text>')
    o.append(f'<text class="HOrb" x="{X0 + 40}" y="{TH / 2 + 52:.1f}" font-size="150" fill="{acc}" opacity=".12" filter="url(#artBlur)">{esc(mono)}</text>')
    return "\n".join(o)


def body(p, width):
    """p: title, desc, tag, num, accent, chips, status, status_col, cta, thumb (data URI) or None."""
    acc = p["accent"]
    o = ['<g clip-path="url(#qcard)">']
    if p.get("thumb"):
        o.append(f'<image href="{p["thumb"]}" x="{X0}" y="0" width="{X1 - X0}" height="{TH}" preserveAspectRatio="xMidYMid slice"/>')
    else:
        o.append(art(p))
    o.append(f'<rect x="{X0}" y="{TH - 90:.1f}" width="{X1 - X0}" height="90" fill="url(#thumbFade)"/>')
    o.append(f'<rect class="qscan" x="{X0}" y="0" width="{X1 - X0}" height="60" fill="url(#qbeam)"/>')
    o.append("</g>")
    o.append(f'<rect x="{X0}" y="{TH:.1f}" width="{X1 - X0}" height="1.5" fill="{acc}" opacity=".85"/>')

    # tag chip + quest number over the thumbnail
    tw = width("HMono", p["tag"], 12, 1.8)
    o.append(f'<rect x="{X0 + 16}" y="16" width="{tw + 26:.1f}" height="28" rx="7" fill="#060914" fill-opacity=".82" stroke="{acc}" stroke-opacity=".7"/>')
    o.append(f'<circle cx="{X0 + 28}" cy="30" r="3.2" fill="{acc}"/>')
    o.append(t("HMono", X0 + 37, 34.5, 12, p["tag"], INK, 1.8))

    inner = X1 - X0 - 2 * PAD
    xl = X0 + PAD
    y = TH + 46
    nw = width("HOrbB", p["num"], 17, 1)
    o.append(t("HOrbB", xl + inner, y, 17, p["num"], acc, 1, "end", ' opacity=".8"'))
    o.append(t("HExoB", xl, y, 25, fit(width, "HExoB", p["title"].upper(), 25, 1, inner - nw - 16), INK, 1))
    y += 30
    for line in wrap(width, "HExo", p["desc"], 15.5, 0.2, inner, 3):
        o.append(t("HExo", xl, y, 15.5, line, MUTED, 0.2))
        y += 22

    # chips
    cy = CH - 112
    x = xl
    for c in p["chips"]:
        cw = width("HMono", c, 12.5, 1.2) + 20
        if x + cw > xl + inner:
            break
        o.append(f'<rect x="{x:.1f}" y="{cy}" width="{cw:.1f}" height="27" rx="6" fill="{acc}" fill-opacity=".08" stroke="{acc}" stroke-opacity=".38"/>')
        o.append(t("HMono", x + 10, cy + 18, 12.5, c, "#D3DEEF", 1.2))
        x += cw + 8

    fy = CH - 52
    o.append(f'<rect x="{xl}" y="{fy - 22}" width="{inner}" height="1" fill="#1D2A44"/>')
    sc = p.get("status_col", acc)
    o.append(f'<circle class="qpulse" cx="{xl + 4}" cy="{fy + 9}" r="4" fill="{sc}"/>')
    o.append(t("HMono", xl + 16, fy + 13.5, 12.5, p["status"], sc, 1.6))
    cta = p.get("cta", "VIEW REPO")
    o.append(t("HMono", xl + inner - 22, fy + 13.5, 12.5, cta, acc, 1.8, "end"))
    o.append(f'<g class="qarr" transform="translate({xl + inner - 14},{fy + 3})" fill="none" stroke="{acc}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M1 10 L11 0 M4 0 H11 V7"/></g>')
    return "\n".join(o)


def defs(accent):
    return f"""<linearGradient id="thumbFade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A1020" stop-opacity="0"/><stop offset="1" stop-color="#0A1020" stop-opacity=".85"/></linearGradient>
<linearGradient id="qbeam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".07"/></linearGradient>
<radialGradient id="artGlow" cx=".25" cy=".6" r=".7"><stop offset="0" stop-color="{accent}" stop-opacity=".28"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>
<pattern id="artGrid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0 H0 V24" fill="none" stroke="#ffffff" stroke-opacity=".04"/></pattern>
<filter id="artBlur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="14"/></filter>
<clipPath id="qcard"><path d="M{X0} {TH} V16 Q{X0} 0.5 {X0 + 16} 0.5 H{X1 - 16} Q{X1} 0.5 {X1} 16 V{TH} Z"/></clipPath>"""


CSS = """.qscan{animation:qscan 7s ease-in-out infinite;opacity:0}
.qpulse{animation:qpulse 2.2s ease-in-out infinite}
.qarr{animation:qarr 3s ease-in-out infinite}
@keyframes qscan{0%{transform:translateY(-60px);opacity:0}10%{opacity:1}55%{transform:translateY(300px);opacity:.7}65%,100%{transform:translateY(300px);opacity:0}}
@keyframes qpulse{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes qarr{0%,70%,100%{opacity:1}80%{opacity:.4}}
@media (prefers-reduced-motion: reduce){*{animation:none!important}}"""


def frame(inner_svg, css_fonts, accent, alt):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}" role="img" aria-label="{esc(alt)}">\n'
            f'<title>{esc(alt)}</title>\n<defs>{defs(accent)}\n<style><![CDATA[\n{css_fonts}\n{CSS}\n]]></style></defs>\n'
            f'<rect x="{X0}" y="0.5" width="{X1 - X0}" height="{CH - 1}" rx="16" fill="#0A1020"/>\n'
            f'{inner_svg}\n'
            f'<rect x="{X0 + .5}" y="1" width="{X1 - X0 - 1}" height="{CH - 2}" rx="15.5" fill="none" stroke="#1C2740"/>\n</svg>\n')
