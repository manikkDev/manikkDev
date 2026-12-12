#!/usr/bin/env python3
"""Generate assets/telemetry.svg (the Telemetry dashboard) from live GitHub data, into assets/telemetry.tpl.svg."""
import json, os, sys, urllib.request, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TPL = os.path.join(ROOT, "assets", "telemetry.tpl.svg")
OUT = os.path.join(ROOT, "assets", "telemetry-dashboard.svg")
SEED = os.path.join(ROOT, ".github", "scripts", "telemetry-seed.json")
USER = "manikkDev"

Q = """
query($login:String!){
 user(login:$login){
  contributionsCollection{
   contributionYears
   totalPullRequestContributions
   totalIssueContributions
   totalRepositoriesWithContributedCommits
   contributionCalendar{ totalContributions weeks{ contributionDays{ contributionCount date weekday } } }
  }
  repositories(ownerAffiliations:OWNER,isFork:false,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){
   nodes{ stargazerCount languages(first:8,orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } }
  }
 }
}"""

Q_COMMITS_YEAR = """
query($login:String!,$from:DateTime!,$to:DateTime!){
 user(login:$login){
  contributionsCollection(from:$from,to:$to){ totalCommitContributions }
 }
}"""

def gql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "telemetry-gen"})
    return json.load(urllib.request.urlopen(req, timeout=30))

def fetch(token):
    d = gql(Q, {"login": USER}, token)["data"]["user"]
    cc = d["contributionsCollection"]
    commits = 0
    for y in cc["contributionYears"]:
        r = gql(Q_COMMITS_YEAR, {"login": USER,
                "from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"}, token)
        commits += r["data"]["user"]["contributionsCollection"]["totalCommitContributions"]
    days = [day for w in cc["contributionCalendar"]["weeks"] for day in w["contributionDays"]]
    longest = run = 0
    lend, lendate = 0, None
    for day in days:
        if day["contributionCount"] > 0:
            run += 1
            longest = max(longest, run)
            if run > lend:
                lend = run
                lendate = day["date"]
        else:
            run = 0
    cur = 0
    for day in reversed(days):
        if day["contributionCount"] > 0:
            cur += 1
        else:
            break
    long_dates = "—"
    if lendate:
        end_d = datetime.date.fromisoformat(lendate)
        start_d = end_d - datetime.timedelta(days=lend - 1)
        long_dates = f"{start_d.strftime('%b %d').upper()}-{end_d.strftime('%b %d').upper()}"
    langs, total_sz, stars = {}, 0, 0
    for repo in d["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
            total_sz += e["size"]
    top = sorted(langs.items(), key=lambda x: -x[1])[:6]
    langs_out = [{"name": n, "pct": round(100 * s / total_sz, 2)} for n, s in top]
    weeks = cc["contributionCalendar"]["weeks"]
    weekly = [sum(dd["contributionCount"] for dd in w["contributionDays"]) for w in weeks[-26:]]
    cal = [[{"c": dd["contributionCount"], "d": dd["date"], "w": dd["weekday"]}
            for dd in w["contributionDays"]] for w in weeks]
    active = sum(1 for day in days if day["contributionCount"] > 0)
    best = max(days, key=lambda x: x["contributionCount"])
    return {
        "stars": stars, "commits": commits,
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "collabs": cc["totalRepositoriesWithContributedCommits"],
        "total": cc["contributionCalendar"]["totalContributions"],
        "cur": cur, "long": longest, "long_dates": long_dates,
        "langs": langs_out, "weekly": weekly, "cal": cal,
        "active": active, "best": best["contributionCount"],
        "best_date": best["date"],
        "since": cc["contributionYears"][-1] if cc["contributionYears"] else 2024,
    }

CY, MG, YL, GR, VI = "#00F5FF", "#FF2BF5", "#FFD23F", "#3DFF7A", "#9D7BFF"
INK, MUTED, DIM = "#E8F1FF", "#9AA9C2", "#4C5A73"
LANG_COL = [CY, MG, YL, GR, VI, "#FF9F43"]
GLYPHS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "glyphs.json"), encoding="utf-8"))
W, H, X0, X1 = 1200, 470, 6, 1194
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def width(fam, text, size, ls=0.0):
    g = GLYPHS.get(fam, {})
    return sum(g.get(c, 0.6) for c in text) * size + ls * len(text)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def t(fam, x, y, size, text, fill, ls=0, anchor="start", extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text class="{fam}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" letter-spacing="{ls}" fill="{fill}"{a}{extra}>{esc(text)}</text>'


def panel(x, y, w, h, col):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#0A1020" fill-opacity=".86" stroke="#1D2A44"/>'
            f'<rect x="{x + 18}" y="{y}" width="{w - 36}" height="1.5" fill="{col}" opacity=".7"/>')


ICONS = {
    "bolt": '<path d="M9.5 1 L3 9 H8 L6.5 15 L13 7 H8Z" fill="none" stroke-linejoin="round"/>',
    "commit": '<circle cx="8" cy="8" r="3" fill="none"/><path d="M1 8 H5 M11 8 H15"/>',
    "flame": '<path d="M8 1 C9 4 13 5.5 13 10 A5 5 0 0 1 3 10 C3 7.5 4.5 6.5 5.5 5 C6 7 7 7.5 7.5 7.5 C7 5 7.5 3 8 1Z" fill="none" stroke-linejoin="round"/>',
    "trophy": '<path d="M5 15h6M8 12v3M4.5 2h7v4a3.5 3.5 0 0 1-7 0V2zM4.5 3.5H2a2 2 0 0 0 2.5 3M11.5 3.5H14a2 2 0 0 1-2.5 3" fill="none" stroke-linecap="round"/>',
}


FLAME = "M30 0 C34 14 52 26 52 48 C52 66 42 80 30 80 C18 80 8 66 8 48 C8 36 15 30 19 20 C21 30 25 33 27 33 C25 22 27 10 30 0Z"


def fire_tile(x, y, w, h, streak):
    """Streak tile: ember-orange frame, a glowing fire bed and a layered, flickering flame."""
    fx, fy = x + w - 82, y + h - 86      # flame box 60x80, base just above the tile floor
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#140A0A" fill-opacity=".92" stroke="#FF6A2A" stroke-opacity=".55"/>',
         f'<rect class="fireGlow" x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="11" fill="url(#fireBed)"/>',
         f'<rect x="{x + 18}" y="{y}" width="{w - 36}" height="1.5" fill="#FF8A3D"/>',
         f'<clipPath id="fireClip"><rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="11"/></clipPath>',
         '<g clip-path="url(#fireClip)">',
         f'<g transform="translate({fx:.1f},{fy}) scale(1.0)">',
         f'<path class="fireGlow" d="{FLAME}" fill="#FF5A1F" opacity=".7" filter="url(#flameBlur)"/>',
         f'<path class="fl fl1" d="{FLAME}" fill="url(#flOuter)"/>',
         f'<g transform="translate(9,22) scale(.7)"><path class="fl fl2" d="{FLAME}" fill="url(#flMid)"/></g>',
         f'<g transform="translate(17,42) scale(.44)"><path class="fl fl3" d="{FLAME}" fill="url(#flCore)"/></g>',
         '</g>']
    for k, (dx, dur, dl, ex) in enumerate([(-8, 1.8, 0, 22), (6, 2.2, .5, 30), (-3, 1.6, 1.1, 36), (10, 2.5, .2, 26), (-12, 2.0, 1.4, 32), (2, 1.7, .8, 40)]):
        o.append(f'<circle class="ember" cx="{fx + ex:.1f}" cy="{fy + 40}" r="{1.3 + (k % 3) * .5:.1f}" fill="{"#FFD23F" if k % 2 else "#FF7A00"}" '
                 f'style="--dx:{dx}px;animation-duration:{dur}s;animation-delay:-{dl}s"/>')
    o.append("</g>")
    return "\n".join(o)


def render_telemetry(data):
    tpl = open(TPL, encoding="utf-8").read()
    now = datetime.datetime.now(IST)
    o = [f'<rect x="{X0}" y="0.5" width="{X1 - X0}" height="{H - 1}" rx="18" fill="url(#bg)"/>', '<g clip-path="url(#card)">',
         f'<rect width="{W}" height="{H}" fill="url(#dots)"/><rect width="{W}" height="{H}" fill="url(#gC)"/><rect width="{W}" height="{H}" fill="url(#gM)"/>']

    TL, TR = 42, W - 42
    o.append(f'<g transform="translate({TL},30)" fill="none" stroke="{CY}" stroke-width="1.4"><path d="M0 11 L4 5 L7 8 L12 1"/></g>')
    o.append(t("HMono", TL + 22, 41, 12.5, "TELEMETRY", MUTED, 3))
    o.append(t("HMono", TL + 22 + width("HMono", "TELEMETRY", 12.5, 3) + 12, 41, 12.5, "/  LIVE METRICS", DIM, 3))
    o.append(t("HMono", TR, 41, 12.5, "SYNCED " + now.strftime("%d %b %Y").upper(), MUTED, 3, "end"))
    o.append(f'<rect x="{TL}" y="60" width="{TR - TL}" height="1" fill="url(#hair)"/>')

    # ---- KPI tiles
    best = datetime.date.fromisoformat(data["best_date"]).strftime("%b %d").upper()
    kpis = [("CONTRIBUTIONS · 1Y", f'{data["total"]:,}', "", f'{data["active"]} ACTIVE DAYS', CY, "bolt"),
            ("TOTAL COMMITS", f'{data["commits"]:,}', "", f'{data["prs"]} PULL REQUESTS', MG, "commit"),
            ("CURRENT STREAK", str(data["cur"]), "DAYS", f'BEST DAY {data["best"]} · {best}', GR, "flame"),
            ("LONGEST STREAK", str(data["long"]), "DAYS", data["long_dates"].replace("-", " – "), YL, "trophy")]
    gap, px = 16, 24
    tw = (W - 2 * px - 3 * gap) / 4
    for i, (lab, val, unit, sub, col, ic) in enumerate(kpis):
        x, y = px + i * (tw + gap), 80
        if ic == "flame":
            col = "#FF9A3D"
            o.append(fire_tile(x, y, round(tw, 1), 116, data["cur"]))
            o.append(t("HMono", x + 44, y + 32.5, 12.5, lab, "#FFC08A", 2))
            o.append(f'<g transform="translate({x + 20:.1f},{y + 20})" stroke="#FFB627" stroke-width="1.5">{ICONS[ic]}</g>')
            o.append(f'<text class="HOrbB heat" x="{x + 20:.1f}" y="{y + 78}" font-size="38" letter-spacing="1.5" fill="url(#fireText)">{esc(val)}</text>')
            dx = x + 20 + width("HOrbB", val, 38, 1.5) + 8
            o.append(t("HExoB", dx, y + 78, 16, "DAYS", "#FFB627", 1.5))
            if data["cur"] >= 3:
                cx = dx + width("HExoB", "DAYS", 16, 1.5) + 10
                cw = width("HMono", "ON FIRE", 10.5, 1.6) + 16
                o.append(f'<rect x="{cx:.1f}" y="{y + 63}" width="{cw:.1f}" height="20" rx="10" fill="#FF5A1F" fill-opacity=".18" stroke="#FF8A3D" stroke-opacity=".6"/>')
                o.append(t("HMono", cx + cw / 2, y + 77, 10.5, "ON FIRE", "#FFC08A", 1.6, "middle"))
            o.append(t("HMono", x + 20, y + 100, 12, sub, "#C9967A", 1.2))
            continue
        o.append(panel(x, y, round(tw, 1), 116, col))
        cls = ' class="pulse"' if ic == "flame" and data["cur"] > 0 else ""
        o.append(f'<g{cls} transform="translate({x + 20:.1f},{y + 20})" stroke="{col}" color="{col}" stroke-width="1.5">{ICONS[ic]}</g>')
        o.append(t("HMono", x + 44, y + 32.5, 12.5, lab, MUTED, 2))
        o.append(t("HOrbB", x + 20, y + 78, 34, val, col, 1.5))
        if unit:
            o.append(t("HExoB", x + 20 + width("HOrbB", val, 34, 1.5) + 8, y + 78, 16, unit, col, 1.5, extra=' opacity=".85"'))
        o.append(t("HMono", x + 20, y + 100, 12, sub, "#7D8CA6", 1.2))

    # ---- weekly activity (last 26 weeks)
    px0, py0, pw, ph = 24, 212, 724, 236
    o.append(panel(px0, py0, pw, ph, CY))
    o.append(t("HMono", px0 + 22, py0 + 32, 13, "WEEKLY ACTIVITY", INK, 3))
    o.append(t("HMono", px0 + 22 + width("HMono", "WEEKLY ACTIVITY", 13, 3) + 10, py0 + 32, 12, "· LAST 26 WEEKS", DIM, 2))
    weekly = data["weekly"][-26:]
    weeks = data.get("cal", [])[-26:]
    mx = max(weekly) or 1
    o.append(t("HMono", px0 + pw - 22, py0 + 32, 12, f"PEAK {mx}/WK", CY, 1.6, "end"))
    cx0, cx1, cy0, cy1 = px0 + 62, px0 + pw - 22, py0 + 58, py0 + ph - 40
    for frac in (0, .5, 1):
        gy = cy1 - (cy1 - cy0) * frac
        o.append(f'<line x1="{cx0}" y1="{gy:.1f}" x2="{cx1}" y2="{gy:.1f}" stroke="#1D2A44" stroke-dasharray="{"0" if frac == 0 else "3 4"}"/>')
        o.append(t("HMono", cx0 - 10, gy + 4, 11.5, str(round(mx * frac)), DIM, 0.5, "end"))
    n = len(weekly)
    slot = (cx1 - cx0) / n
    bw = slot * .64
    last_month = None
    for k, v in enumerate(weekly):
        bx = cx0 + k * slot + (slot - bw) / 2
        h = max(2, (cy1 - cy0) * v / mx)
        fill = "url(#barNow)" if k == n - 1 else ("url(#barHi)" if v == mx else "url(#bar)")
        o.append(f'<rect class="grow" x="{bx:.1f}" y="{cy1 - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="3" fill="{fill}" style="animation-delay:{k * .025:.3f}s"/>')
        if v == mx:
            o.append(t("HMono", bx + bw / 2, cy1 - h - 8, 11.5, str(v), CY, 0.5, "middle"))
        if k < len(weeks):
            m = datetime.date.fromisoformat(weeks[k][0]["d"]).strftime("%b").upper()
            if m != last_month and bx < cx1 - 2.5 * slot:   # keep clear of the NOW label
                o.append(t("HMono", bx, cy1 + 22, 11.5, m, MUTED, 1.4))
                last_month = m
    o.append(t("HMono", cx0 + (n - 1) * slot + slot / 2, cy1 + 22, 11.5, "NOW", MG, 1.4, "middle"))

    # ---- languages
    lx0, lw = px0 + pw + 16, W - px - (px0 + pw + 16)
    o.append(panel(lx0, py0, lw, ph, MG))
    o.append(t("HMono", lx0 + 22, py0 + 32, 13, "LANGUAGES", INK, 3))
    o.append(t("HMono", lx0 + lw - 22, py0 + 32, 12, "BY CODE SIZE", DIM, 2, "end"))
    langs = data["langs"][:6]
    inner = lw - 44
    x = lx0 + 22
    tot = sum(l["pct"] for l in langs) or 1
    for i, l in enumerate(langs):
        w = inner * l["pct"] / tot
        o.append(f'<rect class="fillx" x="{x:.1f}" y="{py0 + 50}" width="{max(w - 2, 2):.1f}" height="10" rx="2" fill="{LANG_COL[i]}" style="animation-delay:{i * .08:.2f}s"/>')
        x += w
    for i, l in enumerate(langs):
        ry = py0 + 92 + i * 23.5
        o.append(f'<rect x="{lx0 + 22}" y="{ry - 10}" width="10" height="10" rx="2" fill="{LANG_COL[i]}"/>')
        o.append(t("HExo", lx0 + 42, ry, 15, l["name"], "#DCE6F5", 0.3))
        pct = f'{l["pct"]:.1f}%'
        o.append(t("HMono", lx0 + lw - 22, ry, 13, pct, LANG_COL[i], 1, "end"))
        bar0 = lx0 + 160
        bar1 = lx0 + lw - 22 - width("HMono", pct, 13, 1) - 14
        o.append(f'<rect x="{bar0}" y="{ry - 7}" width="{bar1 - bar0:.1f}" height="5" rx="2.5" fill="#16203A"/>')
        o.append(f'<rect class="fillx" x="{bar0}" y="{ry - 7}" width="{(bar1 - bar0) * l["pct"] / langs[0]["pct"]:.1f}" height="5" rx="2.5" fill="{LANG_COL[i]}" style="animation-delay:{.2 + i * .08:.2f}s"/>')

    o.append(f'<rect class="sweep" x="-200" y="0" width="160" height="{H}" fill="url(#sweepG)"/>')
    o.append("</g>")
    o.append(f'<rect x="{X0 + .5}" y="1" width="{X1 - X0 - 1}" height="{H - 2}" rx="17.5" fill="none" stroke="#1C2740"/>')
    o.append(f'<rect x="{X0 + 40}" y="0.5" width="{X1 - X0 - 80}" height="1.5" fill="url(#hairC)"/>')
    alt = (f'Telemetry: {data["total"]:,} contributions in the last year, {data["commits"]:,} commits, '
           f'current streak {data["cur"]} days, longest {data["long"]} days. Top languages: ' + ", ".join(f'{l["name"]} {l["pct"]:.0f}%' for l in langs))
    out = tpl.replace("{{BODY}}", "\n".join(o)).replace("{{ALT}}", esc(alt))
    open(OUT, "w", encoding="utf-8", newline="\n").write(out)


def render(data):
    render_telemetry(data)


def main():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    data = None
    if token:
        try:
            data = fetch(token)
            json.dump(data, open(SEED, "w"))
        except Exception as e:
            print("graphql fetch failed, using seed:", e, file=sys.stderr)
    if data is None:
        if not os.path.exists(SEED):
            sys.exit("no token and no seed - refusing to blank assets")
        data = json.load(open(SEED))
    render(data)

if __name__ == "__main__":
    main()
