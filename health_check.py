"""Morning health check: if any job source has failed two mornings in a row, open (or update) a GitHub issue.
GitHub emails the repo owner about new issues and comments, so this is how Kristy hears about breakages."""
import json, os, subprocess, urllib.request
from collections import defaultdict

BASE = (os.environ.get("SITE_URL") or "https://krustywan.github.io/designroles-au").rstrip("/")
today = json.load(open("health.json"))
try:
    yesterday = json.loads(urllib.request.urlopen(BASE + "/health.json", timeout=20).read())
except Exception as e:
    print(f"no previous health record yet ({e}); nothing to compare")
    raise SystemExit(0)
if yesterday.get("date") == today["date"]:
    print("previous record is from today (an extra run); only the morning runs are compared")
    raise SystemExit(0)
both = sorted(set(today["failed"]) & set(yesterday["failed"]))
if not both:
    print("no source has failed two mornings in a row")
    raise SystemExit(0)

by_platform = defaultdict(list)
for name in both:
    platform, _, key = name.partition("/")
    by_platform[platform].append(key or platform)
lines = [f"- **{p}** ({len(v)}): {', '.join(v[:15])}{' and more' if len(v) > 15 else ''}" for p, v in sorted(by_platform.items())]
body = (f"These sources failed on both {yesterday['date']} and {today['date']}. Their roles are kept on the board "
        "for up to 3 days, then drop off.\n\n" + "\n".join(lines) +
        "\n\nCheck the latest Daily scrape run for the exact errors.")
title = f"Daily check: {len(both)} source{'s' if len(both) != 1 else ''} failing two days in a row"
gh = lambda *a: subprocess.run(["gh", *a], capture_output=True, text=True)
open_issues = json.loads(gh("issue", "list", "--label", "health", "--state", "open", "--json", "number").stdout or "[]")
if open_issues:
    gh("issue", "comment", str(open_issues[0]["number"]), "--body", f"**{title}**\n\n{body}")
    print(f"updated issue #{open_issues[0]['number']}")
else:
    gh("label", "create", "health", "--color", "d93f0b", "--description", "Daily check alerts")
    r = gh("issue", "create", "--title", title, "--body", body, "--label", "health")
    print(r.stdout or r.stderr)
