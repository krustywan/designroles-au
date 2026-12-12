import json, urllib.request, sys; sys.path.insert(0,".")
import tagger as T
d=json.loads(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json",timeout=30).read())
for j in d["jobs"]:
    if j["employer"]=="Dept": print("LIVE",json.dumps({k:j.get(k) for k in ("title","location","work_mode","source","remote_apac","url","posted")}))
g=json.loads(urllib.request.urlopen("https://boards-api.greenhouse.io/v1/boards/dept/jobs?content=true",timeout=30).read())
for j in g["jobs"]:
    if "Visual" in j["title"] or "Director" in j["title"]:
        loc=(j.get("location") or {}).get("name","")
        print("GH",j["title"],"|",loc,"| offices",[o.get("name") for o in j.get("offices",[])],"| in_scope",T.in_scope_location(loc,"",""))
