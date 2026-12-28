import json
import os
import textwrap
import urllib.request
from xml.sax.saxutils import escape

LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "kikaaa151")
SKIP = {LOGIN, "Siemens"}
TITLE = "Hi, I'm Kristína"
SUBTITLE = "I build web apps and small tools that solve problems I actually have."
FEATURED = ("BudgetApp", "Tells you how much you can spend today. Budget math in integer cents, category classifier, offline PWA in three languages.", "Angular · TypeScript · Supabase · IndexedDB · Vitest · Playwright")
STACK = ["TypeScript", "JavaScript", "Python", "PowerShell", "Angular", "React", "Next.js", "Node.js", "Tailwind", "PostgreSQL", "Supabase", "Redis", "Docker", "FFmpeg", "Vite", "Vitest"]
PROJECTS = [
    ("LoopSmith", "Turns a short prompt into a vertical video. Next.js, BullMQ and FFmpeg."),
    ("Usilovné labky", "Cat shelter website with filters and an adoption form. React."),
    ("Game Ping Stabilizer", "Tracks latency, jitter and packet loss while you play."),
    ("DBS study tool", "Offline study app for databases, with an SQL practice game."),
]
COLORS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#8b94a3"]
CARD, LINE, FG, MUTED, ACCENT = "#12161d", "#232a35", "#eef1f6", "#a7b0c0", "#56d364"
LEVELS = {"NONE": "#1b212b", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32", "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#56d364"}
STYLE = """<style>
.in{animation:in .6s ease-out both}
.grow{transform-box:fill-box;transform-origin:left;animation:grow 1.1s cubic-bezier(.2,.7,.2,1) both}
.cursor{animation:blink 1.1s steps(1) infinite}
@keyframes in{from{opacity:0;transform:translateY(6px)}}
@keyframes grow{from{transform:scaleX(0)}}
@keyframes blink{50%{opacity:0}}
@media (prefers-reduced-motion:reduce){.in,.grow,.cursor{animation:none}}
</style>"""

QUERY = """query($login: String!) { user(login: $login) {
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
    nodes { name languages(first: 20) { edges { size node { name } } } } }
  contributionsCollection { contributionCalendar { totalContributions
    weeks { contributionDays { contributionLevel } } } } } }"""


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if "errors" in result:
        raise SystemExit(result["errors"])
    langs = {}
    for repo in result["data"]["user"]["repositories"]["nodes"]:
        if repo["name"] not in SKIP:
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                langs[name] = langs.get(name, 0) + edge["size"]
    return langs, result["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def text(x, y, value, size=15, color=MUTED, weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(value)}</text>'


def box(x, y, w, h, fill=CARD, radius=12):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{LINE}"/>'


def delayed(parts, delay, css="in"):
    return f'<g class="{css}" style="animation-delay:{delay:.2f}s">{"".join(parts)}</g>'


def featured(y, inner, columns):
    name, description, tech = FEATURED
    wide = columns == 2
    copy = inner - (300 if wide else 40)
    lines = textwrap.wrap(description, int(copy / 7.4))
    techs = textwrap.wrap(tech, int(copy / 7.2))
    height = 80 + 22 * len(lines) + 20 * len(techs) + (0 if wide else 70)
    parts = [f'<rect x="16" y="{y}" width="{inner}" height="{height}" rx="12" fill="{CARD}" stroke="{ACCENT}" stroke-opacity=".55"/>',
             text(36, y + 34, name, 22, ACCENT, 700), text(36 + 130, y + 33, "latest", 13, MUTED)]
    parts += [text(36, y + 62 + i * 22, line) for i, line in enumerate(lines)]
    parts += [text(36, y + 70 + 22 * len(lines) + i * 20, line, 13, FG) for i, line in enumerate(techs)]
    bx, bw = (16 + inner - 240, 220) if wide else (36, inner - 40)
    by = y + (36 if wide else height - 62)
    bars = [(0.92, COLORS[3]), (0.62, COLORS[5]), (1.0, ACCENT), (0.38, COLORS[5])][: 4 if wide else 3]
    for i, (share, color) in enumerate(bars):
        top = by + i * (22 if wide else 18)
        parts.append(f'<rect x="{bx}" y="{top}" width="{bw}" height="7" rx="3.5" fill="{LINE}"/>')
        parts.append(f'<rect class="grow" style="animation-delay:{0.4 + i * 0.18:.2f}s" x="{bx}" y="{top}" width="{bw * share:.0f}" height="7" rx="3.5" fill="{color}"/>')
    return parts, height


def heatmap(y, inner, columns, calendar):
    weeks = calendar["weeks"] if columns == 2 else calendar["weeks"][-26:]
    step = (inner - 40) / max(len(weeks), 1)
    step = min(step, 15)
    height = 62 + 7 * step
    total = calendar["totalContributions"]
    parts = [box(16, y, inner, height), text(36, y + 30, f"{total} contributions in the last year" + ("" if columns == 2 else " · 6 months shown"), 15, FG, 700)]
    for w, week in enumerate(weeks):
        cells = [f'<rect x="{36 + w * step:.1f}" y="{y + 46 + d * step:.1f}" width="{step - 3:.1f}" height="{step - 3:.1f}" rx="2" fill="{LEVELS[day["contributionLevel"]]}"/>'
                 for d, day in enumerate(week["contributionDays"])]
        parts.append(delayed(cells, 0.3 + w * 0.025))
    return parts, height


def render(langs, calendar, width, columns):
    inner = width - 32
    lines = textwrap.wrap(SUBTITLE, int((inner - 40) / 7.6))
    height = 64 + 22 * len(lines)
    out = [box(16, 16, inner, height), text(36, 52, TITLE, 24, FG, 700),
           f'<rect class="cursor" x="{36 + len(TITLE) * 12.6:.0f}" y="32" width="11" height="23" fill="{ACCENT}"/>']
    out += [text(36, 80 + i * 22, line) for i, line in enumerate(lines)]
    y = height + 28

    parts, height = featured(y, inner, columns)
    out.append(delayed(parts, 0.1))
    y += height + 12

    card = (inner - 12 * (columns - 1)) / columns
    wrapped = [textwrap.wrap(description, int((card - 40) / 7.6)) for _, description in PROJECTS]
    height = 56 + 22 * max(map(len, wrapped))
    for i, ((name, _), description) in enumerate(zip(PROJECTS, wrapped)):
        x, top = 16 + (i % columns) * (card + 12), y + (i // columns) * (height + 12)
        parts = [box(x, top, card, height), text(x + 20, top + 32, name, 18, ACCENT, 700)]
        parts += [text(x + 20, top + 58 + n * 22, line) for n, line in enumerate(description)]
        out.append(delayed(parts, 0.2 + i * 0.12))
    y += -(-len(PROJECTS) // columns) * (height + 12)

    if calendar:
        parts, height = heatmap(y, inner, columns, calendar)
        out += parts
        y += height + 12

    chips, x, row = [], 36, y + 20
    for name in STACK:
        w = len(name) * 8 + 22
        if x + w > width - 36:
            x, row = 36, row + 40
        chips += [box(x, row, w, 30, "none", 15), text(x + 11, row + 20, name, 14, FG)]
        x += w + 8

    ranked = sorted(langs.items(), key=lambda item: -item[1])
    if len(ranked) > 6:
        ranked = ranked[:5] + [("Other", sum(size for _, size in ranked[5:]))]
    total = sum(size for _, size in ranked) or 1
    bar, x = row + 52, 36
    per_row = 2 if columns == 1 else 3
    segments, legend = [], []
    for i, (name, size) in enumerate(ranked):
        part = (inner - 40) * size / total
        segments.append(f'<rect x="{x:.1f}" y="{bar}" width="{max(part - 2, 1):.1f}" height="10" fill="{COLORS[i]}" class="grow"/>')
        x += part
        lx, ly = 36 + (i % per_row) * (inner - 40) / per_row, bar + 38 + (i // per_row) * 26
        legend += [f'<circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{COLORS[i]}"/>',
                   text(lx + 17, ly, f"{name} {size * 100 / total:.0f}%", 14)]
    end = bar + 38 + (-(-len(ranked) // per_row) - 1) * 26 + 20
    out += [box(16, y, inner, end - y), *chips, *segments, *legend]

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{end + 16}" viewBox="0 0 {width} {end + 16}" '
            'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
            f'{STYLE}'
            f'<rect width="{width}" height="{end + 16}" rx="16" fill="#0a0d12"/>' + "".join(out) + "</svg>\n")


def save(langs, calendar=None):
    for name, width, columns in (("profile.svg", 880, 2), ("mobile.svg", 400, 1)):
        with open(name, "w", encoding="utf-8") as file:
            file.write(render(langs, calendar, width, columns))


if __name__ == "__main__":
    save(*fetch())
