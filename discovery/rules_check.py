import json, urllib.request
d=json.loads(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json",timeout=30).read())
d=d if isinstance(d,list) else d.get("jobs",[])
print("LIVE",len(d),"SAFEST present:",any("SAFEST" in j["title"] for j in d),"| QLD Health roles:",[j["title"] for j in d if j["employer"]=="Queensland Health"])
