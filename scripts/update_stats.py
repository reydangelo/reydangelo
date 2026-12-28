"""Refreshes the numbers in header.svg and redraws cards/activity.svg."""
import json
import re
import subprocess
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent
QUERY = """{user(login: "reydangelo") {
  followers { totalCount }
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount nodes { stargazerCount } }
  contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount contributionLevel } } } }
}}"""
reply = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}"], check=True, capture_output=True, text=True, encoding="utf-8")
user = json.loads(reply.stdout)["data"]["user"]
if not user["contributionsCollection"]["contributionCalendar"]["totalContributions"]:
    raise SystemExit("GitHub returned 0 contributions (token cannot see the private profile?); nothing changed.")


def card(name, w, h, label, body, extra=""):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">
<style>
text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
.f {{ opacity: 0; animation: in .8s ease forwards; }}
.p {{ animation: pulse 2.4s ease-in-out infinite; }}
.sweep {{ animation: sweep 7s linear infinite; }}
@keyframes in {{ to {{ opacity: 1; }} }}
@keyframes pulse {{ 50% {{ opacity: .25; }} }}
@keyframes sweep {{ from {{ transform: translateX(-260px); }} to {{ transform: translateX({w}px); }} }}
{extra}
</style>
<defs>
<pattern id="g" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#7aa2ff" stroke-opacity=".07"/></pattern>
<linearGradient id="b"><stop offset="0" stop-color="#58a6ff" stop-opacity="0"/><stop offset=".5" stop-color="#58a6ff"/><stop offset="1" stop-color="#58a6ff" stop-opacity="0"/></linearGradient>
<clipPath id="c"><rect width="{w}" height="{h}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#c)">
<rect width="{w}" height="{h}" fill="#080c1a"/><rect width="{w}" height="{h}" fill="url(#g)"/>
<rect class="sweep" width="260" height="2" fill="url(#b)"/>
{body}
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="22" fill="none" stroke="#7aa2ff" stroke-opacity=".22"/>
</svg>
'''
    (OUT / "cards" / f"{name}.svg").write_text(svg, encoding="utf-8")


def t(x, y, s, size=18, fill="#dbe4ff", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'


def heading(kicker, title):
    return t(48, 52, kicker, 13, "#58a6ff", 'letter-spacing="4"') + t(48, 94, title, 32, "#f0f6ff", 'font-weight="700"')


def fade(delay, inner):
    return f'<g class="f" style="animation-delay:{delay:.2f}s">{inner}</g>'


# Activity
cal = user["contributionsCollection"]["contributionCalendar"]
days = [d for wk in cal["weeks"] for d in wk["contributionDays"]]
active = sum(1 for d in days if d["contributionCount"])
best = run = 0
for d in days:
    run = run + 1 if d["contributionCount"] else 0
    best = max(best, run)
level = {"NONE": "#121a33", "FIRST_QUARTILE": "#17336e", "SECOND_QUARTILE": "#2453b3", "THIRD_QUARTILE": "#3b7cf0", "FOURTH_QUARTILE": "#8ec2ff"}
body = heading("MOMENTUM", "The trail behind the work")
left = (1200 - len(cal["weeks"]) * 20) / 2
for i, wk in enumerate(cal["weeks"]):
    cells = "".join(
        f'<rect x="{left + i * 20:.0f}" y="{126 + date.fromisoformat(d["date"]).isoweekday() % 7 * 20}" width="16" height="16" rx="4" fill="{level[d["contributionLevel"]]}"/>'
        for d in wk["contributionDays"])
    body += fade(.2 + i * .025, cells)
for i, (label, value) in enumerate([("CONTRIBUTIONS, LAST YEAR", f'{cal["totalContributions"]:,}'), ("ACTIVE DAYS", active), ("LONGEST STREAK", f"{best} days")]):
    x = 48 + i * 376
    body += t(x, 310, label, 13, "#8b9cc7", 'letter-spacing="3"') + t(x, 348, value, 30, "#f0f6ff")
card("activity", 1200, 378, "Contribution activity", body)


# Header: the four large figures, in the order repositories, stars, contributions, followers
repos = user["repositories"]
figures = iter([repos["totalCount"], sum(r["stargazerCount"] for r in repos["nodes"]), cal["totalContributions"], user["followers"]["totalCount"]])
header = OUT / "header.svg"
svg, count = re.subn(r'(font-size="30" fill="#f0f6ff">)[0-9,]+(<)', lambda m: f"{m[1]}{next(figures):,}{m[2]}", header.read_text(encoding="utf-8"))
assert count == 4, f"expected 4 figures in header.svg, found {count}"
header.write_text(svg, encoding="utf-8", newline="\n")
