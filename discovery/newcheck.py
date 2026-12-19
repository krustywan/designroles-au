import sys, json, urllib.request
sys.path.insert(0, ".")
import connectors as C, tagger as T
d = json.load(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json", timeout=30))
for j in d["jobs"]:
    if "CSIRO" in j["employer"]:
        print("BOARD", j["title"], "|", j["discipline"], "|", j["location"], "|", j["link_type"], j["url"][:120])
for j in C.sf_classic("career10.successfactors.com", "CSIRO", "CSIRO"):
    print("CAND", j["title"], "| disc:", T.discipline(j["title"], j["description"]), "| loc:", j["location"], "|", j["url"][:120])
    print("DESC", " ".join(j["description"].split())[:900])
