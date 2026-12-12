import json, sys, urllib.request; sys.path.insert(0,".")
import tagger as T
d=json.loads(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json",timeout=30).read())
d=d if isinstance(d,list) else d.get("jobs",[])
print("LIVE",len(d))
for j in d:
    if not T.discipline(j["title"],j.get("description","")): print("DROPS",j["title"],"|",j["employer"])
