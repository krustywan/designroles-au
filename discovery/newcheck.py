import sys, re
sys.path.insert(0, ".")
import connectors as C, tagger as T
for j in C.aps_gazette():
    if "Community & Customer" in j["title"]:
        d = j["description"]
        print("URL", j["url"], "| apply", j.get("apply_url"))
        for m in T.CX_DESIGN.finditer(d):
            print("HIT", repr(d[max(0, m.start()-60):m.end()+60].replace("\n", " ")))
        break
