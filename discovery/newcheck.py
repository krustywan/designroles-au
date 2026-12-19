import json, urllib.request
for base in ("https://designroles.au", "https://krustywan.github.io/designroles-au"):
    try:
        d = json.load(urllib.request.urlopen(base + "/jobs.json", timeout=30)); print("FROM", base, d["generated"], len(d["jobs"])); break
    except Exception as e:
        print("ERR", base, e)
J = d["jobs"]
for i, j in enumerate(J):
    if j["id"].startswith("372e1aa569"):
        print("IDX", i, "page", i // 20 + 1)
        print("ROLE", json.dumps({k: (str(v)[:300]) for k, v in j.items()}, ensure_ascii=False))
print("IDS", [j["id"] for j in J[:3]])
