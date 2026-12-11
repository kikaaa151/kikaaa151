import datetime as dt
import json
import os
import textwrap
import urllib.request
from xml.sax.saxutils import escape

LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "kikaaa151")
SKIP = {LOGIN, "Siemens"}
TITLE = "Welcome to Kristína's Hub"
SUBTITLE = "Web apps and small tools that solve problems I actually have."
STACK = ["TypeScript", "JavaScript", "Python", "PowerShell", "React", "Next.js", "Node.js", "PostgreSQL", "Redis", "Docker", "FFmpeg", "Vite"]
PROJECTS = [
    ("LoopSmith", "Turns a short prompt into a vertical video. Next.js, BullMQ and FFmpeg."),
    ("Usilovné labky", "Cat shelter website prototype with filters and an adoption form. React."),
    ("Game Ping Stabilizer", "Tracks latency, jitter and packet loss while you play. PowerShell, Python."),
    ("DBS study tool", "Offline study app for a database course, with an SQL practice game."),
]
COLORS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23"]
HEAT = ["#1d232d", "#0f5a2a", "#1b8a3a", "#35b653", "#7ee890"]
CARD, LINE, FG, MUTED = "#12161d", "#232a35", "#eef1f6", "#97a1b2"

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }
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
    user = result["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    repos = [r for r in user["repositories"]["nodes"] if r["name"] not in SKIP]
    langs = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            langs[name] = langs.get(name, 0) + edge["size"]
    return {
        "repos": len(repos),
        "total": calendar["totalContributions"],
        "days": {d["date"]: d["contributionCount"] for w in calendar["weeks"] for d in w["contributionDays"]},
        "langs": langs,
    }


def text(x, y, value, size=13, color=FG, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'


def box(x, y, w, h, fill=CARD, radius=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{LINE}"/>'


def render(data):
    out = [box(16, 16, 848, 76), text(36, 48, TITLE, 18, weight=700), text(36, 72, SUBTITLE, 13, MUTED)]

    tiles = [(data["repos"], "Public projects"), (data["total"], "Contributions this year"),
             (sum(1 for n in data["days"].values() if n), "Active days"), (len(data["langs"]), "Languages")]
    for i, (value, label) in enumerate(tiles):
        x = 16 + i * 215
        out += [box(x, 108, 203, 88), text(x + 101, 150, value, 28, weight=700, anchor="middle"),
                text(x + 101, 176, label, 12, MUTED, anchor="middle")]

    out += [box(16, 212, 848, 178), text(36, 240, "Contributions", 14, weight=600),
            text(844, 240, f'{data["total"]} in the last year', 12, MUTED, anchor="end")]
    days = sorted(data["days"])
    first = dt.date.fromisoformat(days[0])
    offset = (first.weekday() + 1) % 7
    month, last_week = None, -4
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(text(36, 276 + row * 15, label, 10, MUTED))
    for day in days:
        date = dt.date.fromisoformat(day)
        week, row = divmod((date - first).days + offset, 7)
        count = data["days"][day]
        level = 0 if not count else 1 if count == 1 else 2 if count < 4 else 3 if count < 10 else 4
        out.append(f'<rect x="{64 + week * 15}" y="{267 + row * 15}" width="12" height="12" rx="2" fill="{HEAT[level]}"/>')
        if row == 0 and date.month != month and week - last_week > 2:
            month, last_week = date.month, week
            out.append(text(64 + week * 15, 260, date.strftime("%b"), 10, MUTED))

    out += [box(16, 406, 848, 214), text(36, 434, "Tech stack & languages", 14, weight=600)]
    x, y = 36, 454
    for name in STACK:
        width = len(name) * 7 + 24
        if x + width > 430:
            x, y = 36, y + 36
        out += [box(x, y, width, 26, "none", 13), text(x + width / 2, y + 17, name, 12, MUTED, anchor="middle")]
        x += width + 8

    ranked = sorted(data["langs"].items(), key=lambda item: -item[1])
    if len(ranked) > 6:
        ranked = ranked[:5] + [("Other", sum(size for _, size in ranked[5:]))]
    total = sum(size for _, size in ranked) or 1
    colors = ["#8b94a3" if name == "Other" else COLORS[i] for i, (name, _) in enumerate(ranked)]
    start = 25
    for i, (name, size) in enumerate(ranked):
        share = size * 100 / total
        dash = max(share - 0.8, 0.4)
        out.append(f'<circle cx="540" cy="520" r="55" pathLength="100" fill="none" stroke="{colors[i]}" stroke-width="18" '
                   f'stroke-dasharray="{dash:.2f} {100 - dash:.2f}" stroke-dashoffset="{start:.2f}"/>')
        start -= share
        ly = 462 + i * 23
        out += [f'<circle cx="640" cy="{ly - 4}" r="5" fill="{colors[i]}"/>', text(654, ly, name),
                text(840, ly, f"{share:.1f}%", 13, MUTED, anchor="end")]

    out.append(text(16, 652, "Notable projects", 15, weight=600))
    for i, (name, description) in enumerate(PROJECTS):
        x, y = 16 + (i % 2) * 430, 668 + (i // 2) * 112
        out += [box(x, y, 418, 100), text(x + 20, y + 30, name, 15, weight=600)]
        out += [text(x + 20, y + 56 + n * 19, line, 12, MUTED) for n, line in enumerate(textwrap.wrap(description, 58))]

    return ('<svg xmlns="http://www.w3.org/2000/svg" width="880" height="896" viewBox="0 0 880 896" '
            'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
            '<rect width="880" height="896" rx="14" fill="#0a0d12"/>' + "".join(out) + "</svg>\n")


if __name__ == "__main__":
    with open("profile.svg", "w", encoding="utf-8") as file:
        file.write(render(fetch()))
