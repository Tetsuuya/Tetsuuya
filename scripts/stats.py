"""Draws the profile graphics in assets/ from public GitHub data. Standard library only."""
import datetime as dt
import html
import json
import os
import re
import urllib.request
from pathlib import Path

USER = "Tetsuuya"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
W = 1200
THEMES = {
    "dark": dict(bg="#0d1117", line="#30363d", ink="#f0f6fc", mute="#9198a1",
                 ramp=["#1c232c", "#0e5a32", "#007d3a", "#26a641", "#39d353"], left=.62, front=.8,
                 flash="#ffe9a8"),
    "light": dict(bg="#ffffff", line="#d1d9e0", ink="#1f2328", mute="#59636e",
                  ramp=["#e6eaef", "#9be9a8", "#40c463", "#30a14e", "#216e39"], left=.74, front=.88,
                  flash="#ffb454"),
}


def get(url):
    headers = {"User-Agent": "profile-readme"}
    if "api.github.com" in url and os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=40) as r:
        return r.read().decode("utf-8")


def load_days():
    page = get(f"https://github.com/users/{USER}/contributions")
    cells = {i: (d, int(l)) for d, i, l in
             re.findall(r'data-date="([\d-]+)" id="([^"]+)" data-level="(\d)"', page)}
    tips = re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(\S+) contribution', page)
    days = sorted((dt.date.fromisoformat(cells[i][0]), 0 if n == "No" else int(n.replace(",", "")), cells[i][1])
                  for i, n in tips if i in cells)
    if len(days) < 360:  # GitHub changed its page: stop, so the last good graphics stay up
        raise SystemExit(f"Only found {len(days)} days of contributions")
    return days


def longest_streak(days):
    best = run = 0
    for _, n, _ in days:
        run = run + 1 if n else 0
        best = max(best, run)
    return best


def shade(color, k):
    return "#" + "".join(f"{round(int(color[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def text(x, y, s, size, fill, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{html.escape(str(s))}</text>')


def panel(t, height, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" '
            f'role="img" font-family="{MONO}"><title>{html.escape(title)}</title>'
            f'<rect x="1" y="1" width="{W - 2}" height="{height - 2}" rx="14" fill="{t["bg"]}" '
            f'stroke="{t["line"]}" stroke-width="2"/>{body}</svg>\n')


BALLOON = (
    '<path d="M0-30c17 0 27 12 27 27C27 12 12 22 8 31H-8C-12 22-27 12-27-3-27-18-17-30 0-30z" fill="#ff7b54"/>'
    '<path d="M0-30c8 0 11 14 11 27S6 24 4 31H-4C-6 24-11 10-11-3S-8-30 0-30z" fill="#ffd166"/>'
    '<path d="M-7 31l2 10M7 31l-2 10" stroke="#9198a1" stroke-width="1.5"/>'
    '<rect x="-7" y="41" width="14" height="10" rx="2" fill="#a9744f"/>')
# Seconds per flight. HEAD_START puts the balloon on screen as soon as the page loads.
FLIGHT, HEAD_START = 24.8, 4
FLIGHT_PATH = "M-30 400C120 385 470 350 560 245S780 130 900 105S1290 75 1390 50"


# Towed behind the balloon, low enough to pass under the headline number
BANNER = ('<path d="M-5 47L-24 54" stroke="#9198a1" stroke-width="1.5"/><g class="banner">'
          '<path d="M-24 42H-158l9 12-9 12H-24z" fill="#ff7b54"/>'
          + '<text x="-86" y="59" font-size="15" font-weight="700" fill="#2b0f06" text-anchor="middle">open to work</text></g>')
STARS = [(500, 60), (560, 118), (612, 44), (668, 92), (730, 58), (790, 112), (838, 40), (905, 74), (960, 36),
         (1010, 112), (1150, 130), (1165, 48), (470, 140), (700, 150)]


def night():
    stars = "".join(f'<circle class="star" style="animation-delay:-{i * .7:.1f}s" cx="{x}" cy="{y}" r="{1.4 + i % 3 * .5:.1f}" '
                    'fill="#dbe7ff"/>' for i, (x, y) in enumerate(STARS))
    moon = ('<circle cx="1090" cy="78" r="46" fill="#ffe9a8" opacity=".07"/>'
            '<path d="M1098 50a29 29 0 1 0 20 42 25 25 0 0 1 -20 -42z" fill="#ffe9a8"/>')
    return stars + moon


def clouds():
    shape = '<path d="M0 0h92a17 17 0 0 0 0-34 13 13 0 0 0-9 2A27 27 0 0 0 33-40 21 21 0 0 0 4-32 16 16 0 0 0 0 0z" fill="#e8eef5"/>'
    return "".join(f'<g transform="translate({x} {y}) scale({k})"><g class="cloud" style="animation-duration:{d}s">{shape}</g></g>'
                   for x, y, k, d in ((540, 96, 1, 17), (780, 62, .7, 23), (1010, 108, 1.15, 20)))


def skyline(t, days, facts, title):
    x0, y0 = 64, 478
    week, day = (18, -5), (10, 6)
    tall = 130 / max(1, max(n for _, n, _ in days))
    start = days[0][0]

    def at(w, d):
        return x0 + w * week[0] + d * day[0], y0 + w * week[1] + d * day[1]

    def poly(points, fill, extra=""):
        return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}Z" fill="{fill}"{extra}/>'

    out = [night() if t is THEMES["dark"] else clouds()]
    placed = [((d - start).days // 7, (d - start).days % 7, n, lv) for d, n, lv in days]
    for w, d, n, lv in sorted(placed, key=lambda p: (-p[0], p[1])):  # back to front
        g, h = .07, max(2, n * tall)
        a, b, c, e = at(w + g, d + g), at(w + 1 - g, d + g), at(w + 1 - g, d + 1 - g), at(w + g, d + 1 - g)
        up = lambda p: (p[0], p[1] - h)
        color = t["ramp"][lv]
        # roofs light up as the balloon passes overhead
        glow = f' class="roof" style="animation-delay:{((a[0] + 30) / 1420 * FLIGHT - HEAD_START) % FLIGHT - FLIGHT:.1f}s"' if n else ""
        out += [poly([a, e, up(e), up(a)], shade(color, t["left"])),
                poly([e, c, up(c), up(e)], shade(color, t["front"])),
                poly([up(a), up(b), up(c), up(e)], color, glow)]
    last = -9
    for i in range(0, len(days), 7):
        first = next((d for d, _, _ in days[i:i + 7] if d.day == 1), None)
        if first and i // 7 - last > 3:
            last = i // 7
            x, y = at(last, 7)
            out.append(text(round(x + 6), round(y + 22), first.strftime("%b"), 17, t["mute"]))
    out += [text(56, 84, "Rhenel Sajol", 40, t["ink"], 700),
            text(56, 118, "full-stack developer", 21, t["mute"]),
            text(56, 212, f'{facts["total"]:,}', 76, t["ink"], 700),
            text(56, 246, "contributions in the last year", 21, t["mute"])]
    for x, (value, label) in zip((560, 730, 900, 1070), facts["row"]):
        out += [text(x, 524, value, 36, t["ink"], 700), text(x, 552, label, 17, t["mute"])]
    style = (f'<style>.roof{{animation:glow {FLIGHT}s linear infinite}}@keyframes glow{{0%,10%{{fill:{t["flash"]}}}35%{{}}}}'
             '.star{animation:twinkle 4s ease-in-out infinite}@keyframes twinkle{50%{opacity:.25}}'
             '.cloud{animation:drift 20s ease-in-out infinite alternate}@keyframes drift{from{transform:translateX(-35px)}to{transform:translateX(35px)}}'
             '.banner{transform-origin:-24px 54px;animation:sway 2.2s ease-in-out infinite alternate}@keyframes sway{from{transform:rotate(-3deg)}to{transform:rotate(3deg)}}'
             '.flame{transform-origin:0 41px;animation:burn .5s ease-in-out infinite alternate}@keyframes burn{to{transform:scaleY(.6)}}'
             '.parked{display:none}@media(prefers-reduced-motion:reduce)'
             '{.roof,.star,.cloud,.banner,.flame{animation:none}.flying{display:none}.parked{display:inline}}</style>')
    flame = '<g class="flame"><circle cy="36" r="12" fill="#ffb454" opacity=".25"/><path d="M0 27q6 8 0 14q-6-6 0-14z" fill="#ffd166"/></g>'
    balloon = BANNER + BALLOON + (flame if t is THEMES["dark"] else "")
    out += [f'<g class="flying">{balloon}<animateMotion dur="{FLIGHT}s" begin="-{HEAD_START}s" repeatCount="indefinite" '
            f'path="{FLIGHT_PATH}"/></g>',
            f'<g class="parked" transform="translate(640 150)">{balloon}</g>']
    return panel(t, 592, title, style + "".join(out))


def main():
    days = load_days()
    repos = [r for r in json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed"))
             if not r["fork"] and r["name"] != USER]
    facts = dict(total=sum(n for _, n, _ in days), row=[
        (sum(n > 0 for _, n, _ in days), "active days"), (max(n for _, n, _ in days), "best day"),
        (longest_streak(days), "day streak"), (len(repos), "repos")])
    r = facts["row"]
    alt = (f'Rhenel Sajol, full-stack developer. {facts["total"]:,} contributions in the last year, {r[0][0]} active days, '
           f'best day {r[1][0]}, longest streak {r[2][0]} days, {r[3][0]} public repos')
    OUT.mkdir(exist_ok=True)
    for name, t in THEMES.items():
        (OUT / f"skyline-{name}.svg").write_text(skyline(t, days, facts, alt), "utf-8", newline="\n")
    readme = ROOT / "README.md"
    page = readme.read_text("utf-8")
    # keep the text version in step with the picture
    page = re.sub(r'(src="assets/skyline-light\.svg" alt=")[^"]*', lambda m: m[1] + html.escape(alt), page)
    readme.write_text(page, "utf-8", newline="\n")
    print(alt)


if __name__ == "__main__":
    main()
