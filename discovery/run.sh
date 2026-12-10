#!/usr/bin/env bash
python3 - <<'PY'
import json, urllib.request
d=json.loads(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json").read())
for j in d["jobs"]:
    if j.get("work_mode")=="Remote" or not j.get("states"):
        print("J", j["title"][:50], "|", j["employer"], "|", j.get("location"), "|", j.get("source"), "|", j.get("states"), "|", j.get("remote_apac"), "|", j.get("task"))
PY
