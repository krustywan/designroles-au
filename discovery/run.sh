#!/usr/bin/env bash
python3 - <<'PY'
import json, re, connectors as C, tagger as T
src=json.load(open("sources.json"))
def old_ok(loc,w,d):
    if T.AU_RE.search(loc or ""): return True
    return bool(re.search(r"remote", f"{loc} {w}", re.I) and (T.APAC_RE.search(loc or "") or re.search(r"(based|located|living|reside) (in|within) australia|australia[- ]based|apac|australian time ?zone|aest", d or "", re.I)))
for kind,fn in [("greenhouse",C.greenhouse),("lever",C.lever),("ashby",C.ashby)]:
    for e in src[kind]:
        try:
            for j in fn(*e[:2]):
                if T.discipline(j["title"], j.get("description","")) and old_ok(j["location"], j.get("workplace",""), j.get("description","")) and not T.in_scope_location(j["location"], j.get("workplace",""), j.get("description","")):
                    print("X", kind, j["employer"], "|", j["title"][:50], "|", j["location"])
        except Exception as ex: pass
PY
