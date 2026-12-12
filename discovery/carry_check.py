import json, urllib.request, sys; sys.path.insert(0,".")
import run
d=json.loads(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json",timeout=30).read())
print("CHECK",len(d["jobs"]),"dropped:",[(j["title"],j["employer"],j["location"]) for j in d["jobs"] if not run.still_in_scope(j)])
