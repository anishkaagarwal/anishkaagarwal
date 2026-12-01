"""Render a "Current Streak" SVG card from the GitHub contribution calendar.

Usage: GITHUB_TOKEN=... USERNAME=... python scripts/streak.py [out.svg]
Standard library only, so the workflow needs no pip install.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch_days(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "streak-card"},
    )
    with urllib.request.urlopen(req) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise SystemExit(payload["errors"])
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in weeks for d in w["contributionDays"]]


def current_streak(days):
    """Consecutive days with contributions ending today, or yesterday if
    today has none yet (so the streak doesn't drop to 0 every morning)."""
    days = sorted(days)
    if days and days[-1][1] == 0:
        days = days[:-1]
    count, start, end = 0, None, None
    for date, n in reversed(days):
        if n == 0:
            break
        count += 1
        start = date
        end = end or date
    return count, start, end


def fmt(d):
    return f"{d:%b} {d.day}"


def render(count, start, end):
    if count == 0:
        label = "No active streak"
    elif start == end:
        label = fmt(end)
    else:
        label = f"{fmt(start)} - {fmt(end)}"
    # Same look as the github-readme-streak-stats "tokyonight"-style column.
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200" viewBox="0 0 300 200">
  <style>
    .num {{ font: 700 30px 'Segoe UI', Ubuntu, sans-serif; fill: #bf91f3; }}
    .lbl {{ font: 700 16px 'Segoe UI', Ubuntu, sans-serif; fill: #8a5cf5; }}
    .date {{ font: 400 13px 'Segoe UI', Ubuntu, sans-serif; fill: #38bdae; }}
  </style>
  <rect width="300" height="200" rx="6" fill="#1a1b27"/>
  <circle cx="150" cy="71" r="40" fill="none" stroke="#8a5cf5" stroke-width="5"
          stroke-dasharray="225 26" stroke-dashoffset="-13" transform="rotate(-90 150 71)"/>
  <g transform="translate(138 18)" fill="#e9459b">
    <path d="M12 0c.6 4.3-1.4 6.6-3.4 9C6.6 11.4 4.5 13.8 4.5 17.5 4.5 22 8 25.5 12 25.5s7.5-3.5 7.5-8c0-3-1.5-5.3-3-7.2-.3 1.6-1.2 2.8-2.4 3.4.6-4.3-.4-9.8-2.1-13.7z"/>
    <path d="M12 23c-2 0-3.5-1.5-3.5-3.4 0-1.9 1.4-3 2.4-4.2.2 1 .8 1.6 1.6 1.9.1-1.2.7-2.4 1.8-3.3.3 1.5 1.2 2.6 1.2 4.2 0 2.4-1.5 4.8-3.5 4.8z" fill="#1a1b27"/>
  </g>
  <text class="num" x="150" y="82" text-anchor="middle">{count}</text>
  <text class="lbl" x="150" y="146" text-anchor="middle">Current Streak</text>
  <text class="date" x="150" y="174" text-anchor="middle">{label}</text>
</svg>
"""


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "profile-3d-contrib/streak.svg"
    days = fetch_days(os.environ["USERNAME"], os.environ["GITHUB_TOKEN"])
    count, start, end = current_streak(days)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(count, start, end))
    print(f"streak={count} ({start} -> {end})")


if __name__ == "__main__":
    main()
