import json, urllib.request
d = json.load(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json", timeout=30))
print("GEN", d["generated"], len(d["jobs"]))
for j in d["jobs"]:
    if j["source"] == "aps-gazette" or "Indigenous" in j["employer"]:
        print("ROW", j["id"], j["employer"][:30], "|", j["title"][:60], "|", j["discipline"], "|", j["link_type"], j["url"][:110], "| carried", j.get("carried"))
