"""Run each source in a sources file and report what it finds. Used by the probe workflow."""
import json, sys, time, traceback, os
sys.path.insert(0, ".")
import connectors as C, tagger as T

S = json.load(open(sys.argv[1]))
CALL = {
    "workday": lambda x: C.workday(x[0], x[1], x[2], x[3]),
    "oracle": lambda x: C.oracle(x[0], x[1], x[2]),
    "successfactors": lambda x: C.sf_rss(x[0], x[1], x[3] if len(x) > 3 else "en_US"),
    "pageup_site": lambda x: C.pageup_site(x[0], x[1]),
    "pageup": lambda x: C.pageup(x[0], x[1], x[2]),
    "smartrecruiters": lambda x: C.smartrecruiters(x[0], x[1]),
    "avature": lambda x: C.avature(x[0], x[1]),
    "radancy": lambda x: C.radancy(x[0], x[1]),
    "eightfold": lambda x: C.eightfold(x[0], x[1], x[2]),
    "phenom": lambda x: C.phenom(x[0], x[1]),
}
os.makedirs("discovery/out", exist_ok=True)
import concurrent.futures as cf
out = []
CALL["greenhouse"] = lambda x: C.greenhouse(x[0], x[1])
CALL["lever"] = lambda x: C.lever(x[0], x[1])
CALL["ashby"] = lambda x: C.ashby(x[0], x[1])
CALL["careers_site"] = lambda x: C.listing_site(x[0], x[1], x[2], x[4], x[5] if len(x) > 5 else 15)
CALL["jobadder"] = lambda x: C.jobadder(x[0], x[1], x[2])
CALL["gem"] = lambda x: C.gem(x[0], x[1])
CALL["workable"] = lambda x: C.workable(x[0], x[1])
def one(job):
        plat, x = job
        t0, n, keep, err, titles, got = time.time(), 0, 0, "", [], []
        try:
            for j in CALL[plat](x):
                n += 1
                d_ok = T.discipline(j["title"], j["description"])
                l_ok = T.in_scope_location(j["location"], j.get("workplace", ""), j["description"])
                if not (d_ok and l_ok):
                    print(f"  REJECT {plat} {j['employer'][:20]} | {j['title'][:50]} | {'' if d_ok else 'not-design'} {'' if l_ok else 'not-AU:' + j['location'][:30]}", flush=True)
                if d_ok and l_ok:
                    keep += 1
                    titles.append(j["title"][:50])
                    got.append(dict(j, sector=x[-1] if plat != "successfactors" else x[2]))
        except Exception as e:
            err = f"{type(e).__name__}: {str(e)[:100]}"
        name = x[2] if plat in ("careers_site", "jobadder") else x[3] if plat == "workday" else x[2] if plat in ("oracle", "eightfold", "pageup") else x[1]
        print(f"TEST {plat:15} {str(name)[:28]:28} cand={n:3} kept={keep:2} {int(time.time()-t0):4}s {err} {titles[:3]}", flush=True)
        return got
jobs = [(p, x) for p, rows in S.items() if p in CALL for x in rows]
with cf.ThreadPoolExecutor(8) as ex:
    for got in ex.map(one, jobs):
        out.extend(got)
json.dump(out, open("discovery/out/test_raw.json", "w"))
print("TOTAL kept", len(out))
