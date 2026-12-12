"""Fills assets/header.tpl.svg with live data -> assets/header.svg.

Runs in CI (stdlib only). Data: profile stats, contributions, and the "Now building"
card = the most recently pushed public repo that isn't ignored in .github/now.json.
Fail-safe: if a required fetch fails, the previous header.svg is kept.
"""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

USER = "manikkDev"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
TPL, OUT = os.path.join(ROOT, "assets", "header.tpl.svg"), os.path.join(ROOT, "assets", "header.svg")
STATE = os.path.join(ROOT, "assets", "header.data.json")
CONF = json.load(open(os.path.join(ROOT, ".github", "now.json"), encoding="utf-8"))
GLYPHS = json.load(open(os.path.join(HERE, "glyphs.json"), encoding="utf-8"))
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
IST = timezone(timedelta(hours=5, minutes=30))

CY, MG, YL, GR, AMBER = "#00F5FF", "#FF2BF5", "#FFD23F", "#3DFF7A", "#FFB547"
INK, MUTED, DIM = "#E8F1FF", "#8D9BB4", "#4C5A73"
LANG_COLORS = [CY, MG, YL, GR]
ENGINE = {"Luau": "ROBLOX STUDIO", "Lua": "ROBLOX STUDIO", "C#": "UNITY", "C++": "UNREAL ENGINE",
          "TypeScript": "WEB", "JavaScript": "WEB", "HTML": "WEB", "Python": "PYTHON", "GDScript": "GODOT"}


def get(url, raw=False):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-header"})
    if TOKEN and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read().decode("utf-8")
    return body if raw else json.loads(body)


def graphql(query):
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": query}).encode(),
                                 headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": "profile-header"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


# ---------------------------------------------------------------- text helpers
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def width(fam, text, size, ls=0.0):
    g = GLYPHS[fam]
    return sum(g.get(c, 0.6) for c in text) * size + ls * len(text)


def fit(fam, text, size, ls, maxw):
    if width(fam, text, size, ls) <= maxw:
        return text
    while text and width(fam, text + "…", size, ls) > maxw:
        text = text[:-1]
    return text.rstrip(" ·-") + "…"


def wrap2(fam, text, size, ls, maxw):
    words, lines = text.split(), [""]
    for w in words:
        trial = (lines[-1] + " " + w).strip()
        if width(fam, trial, size, ls) <= maxw or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(w)
    if len(lines) > 2:
        lines = [lines[0], " ".join(lines[1:])]
    return [fit(fam, l, size, ls, maxw) for l in lines]


def t(fam, x, y, size, text, fill, ls=0, anchor="start"):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text class="{fam}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" letter-spacing="{ls}" fill="{fill}"{a}>{esc(text)}</text>'


def pretty(name):
    return name.replace("-", " ").replace("_", " ").upper()


def ago(dt, now):
    days = (now.astimezone(IST).date() - dt.astimezone(IST).date()).days
    if days <= 0:
        return "TODAY"
    if days == 1:
        return "YESTERDAY"
    if days < 30:
        return f"{days} DAYS AGO"
    return f"{days // 30} MO AGO"


def parse(ts):
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def ignored(name):
    for pat in CONF.get("ignore", []) + [USER]:
        if pat.endswith("*") and name.startswith(pat[:-1]) or name == pat:
            return True
    return False


# ---------------------------------------------------------------- data
def collect(now, prev):
    user = get(f"https://api.github.com/users/{USER}")
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&sort=pushed")
    data = {"followers": user["followers"], "repos": user["public_repos"],
            "stars": sum(r["stargazers_count"] for r in repos)}

    # komarev counts every fetch as a view, so read it once per IST day
    today = now.astimezone(IST).date().isoformat()
    if prev.get("views_date") == today and prev.get("views"):
        data["views"], data["views_date"] = prev["views"], today
    else:
        import re
        svg = get(f"https://komarev.com/ghpvc/?username={USER}", raw=True)
        digits = [s.strip() for s in re.findall(r">([^<]+)<", svg) if s.strip().isdigit()]
        n = len(digits)
        data["views"] = "".join(digits[: n // 2]) if n >= 2 and digits[: n // 2] == digits[n // 2:] else digits[-1]
        data["views_date"] = today

    try:
        q = f'{{user(login:"{USER}"){{contributionsCollection{{contributionCalendar{{totalContributions}}}}}}}}'
        data["contrib"] = graphql(q)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    except Exception:
        data["contrib"] = prev.get("contrib", "—")

    live = [r for r in repos if not r["fork"] and not r["archived"] and not ignored(r["name"])]
    pin = CONF.get("pin")
    if pin:
        live.sort(key=lambda r: r["name"] != pin)
    projects = []
    for r in live[:3]:
        p = {"name": r["name"], "desc": (CONF.get("titles", {}).get(r["name"], {}).get("desc") or r["description"] or ""),
             "title": CONF.get("titles", {}).get(r["name"], {}).get("title") or pretty(r["name"]),
             "lang": r["language"] or "", "pushed": r["pushed_at"]}
        projects.append(p)
    top = projects[0]
    langs = get(f"https://api.github.com/repos/{USER}/{top['name']}/languages")
    total = sum(langs.values()) or 1
    top["langs"] = [(k, v / total) for k, v in sorted(langs.items(), key=lambda kv: -kv[1])]
    since = (now - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    commits = get(f"https://api.github.com/repos/{USER}/{top['name']}/commits?since={since}&per_page=100")
    top["commits7"] = len(commits)
    data["projects"] = projects

    # 4th featured card: newest public repo that isn't one of the hand-picked three
    featured = set(CONF.get("featured", []))
    nxt = next((r for r in repos if not r["fork"] and not r["archived"] and not ignored(r["name"])
                and r["name"] not in featured), None)
    if nxt:
        ll = get(f"https://api.github.com/repos/{USER}/{nxt['name']}/languages")
        tot = sum(ll.values()) or 1
        data["latest"] = {"name": nxt["name"], "title": CONF.get("titles", {}).get(nxt["name"], {}).get("title") or pretty(nxt["name"]),
                          "desc": CONF.get("titles", {}).get(nxt["name"], {}).get("desc") or nxt["description"] or "",
                          "lang": nxt["language"] or "", "pushed": nxt["pushed_at"], "stars": nxt["stargazers_count"],
                          "langs": [k for k, _ in sorted(ll.items(), key=lambda kv: -kv[1])][:3]}
    return data


# ---------------------------------------------------------------- card
def card(d, now):
    # geometry must match the frame drawn by build-header.py
    x0, y0, cw, ch = 756, 88, 380, 316
    xl, xr = x0 + 24, x0 + cw - 24
    inner = xr - xl
    p = d["projects"][0]
    pushed = parse(p["pushed"])
    hours = (now - pushed).total_seconds() / 3600
    o = []

    # status chip
    if hours < 24:
        label, col, cls = "ACTIVE", GR, "pulse"
    else:
        label, col, cls = f"IDLE · {int(hours // 24)}D", AMBER, ""
    tw = width("HMono", label, 12, 1.6)
    cx1 = xr
    cx0 = cx1 - tw - 30
    o.append(f'<rect x="{cx0:.1f}" y="{y0 + 17}" width="{cx1 - cx0:.1f}" height="21" rx="10.5" fill="{col}" fill-opacity=".1" stroke="{col}" stroke-opacity=".35"/>')
    o.append(f'<circle class="{cls}" cx="{cx0 + 12:.1f}" cy="{y0 + 27.5}" r="3" fill="{col}"/>')
    o.append(t("HMono", cx0 + 21, y0 + 32, 12, label, col, 1.6))

    # title: shrink to one line (24 -> 18px) before wrapping; a wrapped title drops the description
    title = p["title"].upper()
    tsize = 24
    while tsize > 18 and width("HExoB", title, tsize, 1) > inner:
        tsize -= 1
    tlines = [title] if width("HExoB", title, tsize, 1) <= inner else wrap2("HExoB", title, tsize, 1, inner)
    y = y0 + 84
    for line in tlines:
        o.append(t("HExoB", xl, y, tsize, line, INK, 1))
        y += tsize + 5
    engine = ENGINE.get(p["lang"], "")
    lang = p["lang"].upper()
    meta = " · ".join(dict.fromkeys(x for x in (engine, lang) if x)) or "CODE"
    o.append(t("HMono", xl, y - 3, 12, meta, CY, 1.8))
    if p["desc"] and len(tlines) == 1:
        o.append(t("HMono", xl, y + 16, 12, fit("HMono", p["desc"], 12, 0, inner), "#93A2BC", 0))
        y += 18

    # language composition
    yb = y + 12
    langs = p["langs"][:4] or [("CODE", 1.0)]
    x = xl
    segs = []
    for i, (name, share) in enumerate(langs):
        w = max(inner * share - 2, 2) if i < len(langs) - 1 else xr - x
        segs.append(f'<rect x="{x:.1f}" y="{yb}" width="{w:.1f}" height="6" rx="1.5" fill="{LANG_COLORS[i]}"/>')
        x += w + 2
    o.append("".join(segs))
    lx = xl
    for i, (name, share) in enumerate(langs[:3]):
        lab = f"{name.upper()} {round(share * 100)}%"
        lw = 12 + width("HMono", lab, 11.5, 1)
        if lx + lw > xr:
            break
        o.append(f'<rect x="{lx:.1f}" y="{yb + 15}" width="7" height="7" rx="1.5" fill="{LANG_COLORS[i]}"/>')
        o.append(t("HMono", lx + 12, yb + 22.5, 11.5, lab, MUTED, 1))
        lx += lw + 16

    # metrics, anchored to the card bottom
    ym = y0 + ch - 116
    half = xl + inner / 2
    o.append(f'<rect x="{xl}" y="{ym - 20}" width="{inner}" height="1" fill="#1D2A44"/>')
    o.append(t("HMono", xl, ym, 12, "COMMITS · 7D", MUTED, 1.6))
    o.append(t("HMono", half, ym, 12, "LAST PUSH", MUTED, 1.6))
    c7 = "99+" if p["commits7"] >= 100 else str(p["commits7"])
    o.append(t("HOrbB", xl, ym + 24, 20, c7, CY, 1.5))
    o.append(t("HOrbB", half, ym + 24, 16, ago(pushed, now), INK, 1.2))

    # also active: stacked rows, label in the left gutter
    others = d["projects"][1:3]
    yd = y0 + ch - 70
    o.append(f'<rect x="{xl}" y="{yd}" width="{inner}" height="1" fill="#1D2A44"/>')
    o.append(t("HMono", xl, yd + 22, 11.5, "ALSO", MUTED, 1.6))
    nx = xl + 56
    for i, q in enumerate(others):
        yy = yd + 22 + i * 21
        when = ago(parse(q["pushed"]), now).replace(" DAYS AGO", "D").replace("YESTERDAY", "1D").replace("TODAY", "NOW")
        name = fit("HExoB", q["title"].upper(), 14, 0.5, xr - nx - 14 - width("HMono", when, 12, 1) - 12)
        o.append(f'<circle cx="{nx + 3:.1f}" cy="{yy - 4}" r="3" fill="{LANG_COLORS[(i + 1) % 4]}"/>')
        o.append(t("HExoB", nx + 13, yy, 14, name, "#D3DEEF", 0.5))
        o.append(t("HMono", xr, yy, 12, when, MUTED, 1, "end"))
    return "\n".join(o)


def render_latest(d, now):
    """Draws assets/quests/latest.svg and points the README card at the repo."""
    import base64, re
    sys.path.insert(0, HERE)
    import questcard as qc
    L_ = d.get("latest")
    if not L_:
        return
    pushed = parse(L_["pushed"])
    hours = (now - pushed).total_seconds() / 3600
    when = ago(pushed, now)
    engine = ENGINE.get(L_["lang"], "")
    chips = list(dict.fromkeys([engine] + [x.upper() for x in L_["langs"]])) if engine else [x.upper() for x in L_["langs"]]
    desc = L_["desc"] or f"Fresh off the workbench: a {L_['lang'] or 'new'} project I pushed {when.lower()}. This card follows whatever I ship next."
    p = {"title": L_["title"], "desc": desc, "tag": "LATEST PUSH · AUTO", "num": "04", "accent": CY,
         "chips": [c for c in chips if c][:5] or ["CODE"],
         "status": ("PUSHED " + when) if when != "TODAY" else "PUSHED TODAY",
         "status_col": GR if hours < 24 else AMBER, "cta": "VIEW REPO",
         "lang_colors": LANG_COLORS[:max(1, len(L_["langs"]))]}
    thumb = CONF.get("thumbs", {}).get(L_["name"])
    if thumb and os.path.exists(os.path.join(ROOT, thumb)):
        p["thumb"] = "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(ROOT, thumb), "rb").read()).decode()
    tpl = open(os.path.join(ROOT, "assets", "quests", "latest.tpl.svg"), encoding="utf-8").read()
    svg = tpl.replace("{{BODY}}", qc.body(p, width)).replace("{{ALT}}", qc.esc(f"Latest push: {L_['title']}. {desc}"))
    open(os.path.join(ROOT, "assets", "quests", "latest.svg"), "w", encoding="utf-8").write(svg)
    readme = os.path.join(ROOT, "README.md")
    text = open(readme, encoding="utf-8").read()
    new = re.sub(r'<a href="[^"]*"(><img src="\./assets/quests/latest\.svg)', f'<a href="https://github.com/{USER}/{L_["name"]}"\\1', text)
    if new != text:
        open(readme, "w", encoding="utf-8").write(new)


def render_profile():
    """Embeds the current GitHub avatar into the profile card (an <img> SVG can't load remote images)."""
    import base64
    tpl = os.path.join(ROOT, "assets", "profile.tpl.svg")
    try:
        url = get(f"https://api.github.com/users/{USER}")["avatar_url"]
        req = urllib.request.Request(url + ("&" if "?" in url else "?") + "s=320", headers={"User-Agent": "profile-header"})
        with urllib.request.urlopen(req, timeout=20) as r:
            mime, img = r.headers.get_content_type(), r.read()
    except Exception as e:
        print(f"avatar fetch failed ({e}); keeping existing profile.svg")
        return
    svg = open(tpl, encoding="utf-8").read().replace("{{AVATAR}}", f"data:{mime};base64,{base64.b64encode(img).decode()}")
    open(os.path.join(ROOT, "assets", "profile.svg"), "w", encoding="utf-8").write(svg)


def main():
    now = datetime.now(timezone.utc)
    prev = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    try:
        d = collect(now, prev)
    except Exception as e:  # network/API trouble: keep the last good header
        print(f"fetch failed ({e}); keeping existing header.svg")
        return
    svg = open(TPL, encoding="utf-8").read()
    fmt = lambda n: f"{n:,}" if isinstance(n, int) else str(n)
    for k, v in {"VIEWS": d["views"], "FOLLOWERS": fmt(d["followers"]), "STARS": fmt(d["stars"]),
                 "REPOS": fmt(d["repos"]), "CONTRIB": fmt(d["contrib"]),
                 "SYNCED": "SYNCED " + now.astimezone(IST).strftime("%d %b %Y").upper(),
                 "NOW_CARD": card(d, now)}.items():
        svg = svg.replace("{{" + k + "}}", str(v))
    assert "{{" not in svg
    open(OUT, "w", encoding="utf-8").write(svg)
    json.dump(d, open(STATE, "w", encoding="utf-8"), indent=1)
    render_profile()
    render_latest(d, now)
    p = d["projects"][0]
    print(f"views={d['views']} followers={d['followers']} stars={d['stars']} repos={d['repos']} "
          f"contrib={d['contrib']} now={p['name']} commits7={p['commits7']}")


if __name__ == "__main__":
    main()
