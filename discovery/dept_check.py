import json, urllib.request, re
d=json.loads(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json",timeout=30).read())
print("LIVE generated",d.get("generated"),"count",len(d["jobs"]),"| visual:",[(j["title"],j["employer"],j["location"]) for j in d["jobs"] if "isual" in j["title"] or "Dept" in j["employer"]])
h=urllib.request.urlopen("https://krustywan.github.io/designroles-au/",timeout=30).read().decode("utf8","ignore")
print("HTML has 'Director, Visual Design':", "Director, Visual Design" in h, "| San Francisco:", "San Francisco" in h)
