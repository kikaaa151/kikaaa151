import json
import os
import textwrap
import urllib.request
from xml.sax.saxutils import escape

LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "kikaaa151")
SKIP = {LOGIN, "Siemens"}
TITLE = "Hi, I'm Kristína"
SUBTITLE = "I build web apps and small tools that solve problems I actually have."
STACK = ["TypeScript", "JavaScript", "Python", "PowerShell", "React", "Next.js", "Node.js", "PostgreSQL", "Redis", "Docker", "FFmpeg", "Vite"]
PROJECTS = [
    ("LoopSmith", "Turns a short prompt into a vertical video. Next.js, BullMQ and FFmpeg."),
    ("Usilovné labky", "Cat shelter website with filters and an adoption form. React."),
    ("Game Ping Stabilizer", "Tracks latency, jitter and packet loss while you play."),
    ("DBS study tool", "Offline study app for databases, with an SQL practice game."),
]
COLORS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#8b94a3"]
CARD, LINE, FG, MUTED, ACCENT = "#12161d", "#232a35", "#eef1f6", "#a7b0c0", "#56d364"

QUERY = """query($login: String!) { user(login: $login) {
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
    nodes { name languages(first: 20) { edges { size node { name } } } } } } }"""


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
    return langs


def text(x, y, value, size=15, color=MUTED, weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(value)}</text>'


def box(x, y, w, h, fill=CARD, radius=12):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{LINE}"/>'


def render(langs, width, columns):
    inner = width - 32
    lines = textwrap.wrap(SUBTITLE, int((inner - 40) / 7.6))
    height = 64 + 22 * len(lines)
    out = [box(16, 16, inner, height), text(36, 52, TITLE, 24, FG, 700)]
    out += [text(36, 80 + i * 22, line) for i, line in enumerate(lines)]
    y = height + 28

    card = (inner - 12 * (columns - 1)) / columns
    wrapped = [textwrap.wrap(description, int((card - 40) / 7.6)) for _, description in PROJECTS]
    height = 56 + 22 * max(map(len, wrapped))
    for i, ((name, _), description) in enumerate(zip(PROJECTS, wrapped)):
        x, top = 16 + (i % columns) * (card + 12), y + (i // columns) * (height + 12)
        out += [box(x, top, card, height), text(x + 20, top + 32, name, 18, ACCENT, 700)]
        out += [text(x + 20, top + 58 + n * 22, line) for n, line in enumerate(description)]
    y += -(-len(PROJECTS) // columns) * (height + 12)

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
        segments.append(f'<rect x="{x:.1f}" y="{bar}" width="{max(part - 2, 1):.1f}" height="10" fill="{COLORS[i]}"/>')
        x += part
        lx, ly = 36 + (i % per_row) * (inner - 40) / per_row, bar + 38 + (i // per_row) * 26
        legend += [f'<circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{COLORS[i]}"/>',
                   text(lx + 17, ly, f"{name} {size * 100 / total:.0f}%", 14)]
    end = bar + 38 + (-(-len(ranked) // per_row) - 1) * 26 + 20
    out += [box(16, y, inner, end - y), *chips, *segments, *legend]

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{end + 16}" viewBox="0 0 {width} {end + 16}" '
            'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
            f'<rect width="{width}" height="{end + 16}" rx="16" fill="#0a0d12"/>' + "".join(out) + "</svg>\n")


def save(langs):
    for name, width, columns in (("profile.svg", 880, 2), ("mobile.svg", 400, 1)):
        with open(name, "w", encoding="utf-8") as file:
            file.write(render(langs, width, columns))


if __name__ == "__main__":
    save(fetch())
