import sys, json, urllib.request
sys.path.insert(0, ".")
import tagger as T
d = json.load(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json", timeout=30))
for j in d["jobs"]:
    if T.discipline(j["title"], j.get("summary", "")) is None:
        print("DROP", j["employer"][:30], "|", j["title"][:80])
print("DONE", len(d["jobs"]))
