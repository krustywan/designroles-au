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
        for k, v in j.items():
            print("F", k, "=", str(v)[:700].replace("\n", " / "))
        try:
            r = urllib.request.urlopen(urllib.request.Request(j["url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=30)
            b = r.read().decode("utf8", "ignore")
            import re
            print("LAND", r.status, r.geturl()[:200], "|", (re.search(r"<title>(.*?)</title>", b, re.S) or [0, ""])[1][:120].strip(), "| has title:", "Community" in b)
        except Exception as e:
            print("LAND ERR", e)
print("IDS", [j["id"] for j in J[:3]])
