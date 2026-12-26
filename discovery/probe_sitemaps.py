"""Test only: can GitHub read Workday's published sitemaps? One request each, then one polite retry for refusals."""
import json, re, time, urllib.request, urllib.error
UA = "Mozilla/5.0 (compatible; DesignRolesAU/1.0; +https://designroles.au/)"
todo = [w[:4] for w in json.load(open("sources.json"))["workday"]]
for attempt in (1, 2):
    failed = []
    for h, t, s, e in todo:
        try:
            r = urllib.request.urlopen(urllib.request.Request(f"https://{h}/{s}/siteMap.xml", headers={"User-Agent": UA}), timeout=40)
            n = len(re.findall(r"<loc>", r.read().decode("utf8", "ignore")))
            print(f"PROBE try{attempt} ok   {h.split('.')[1]} {e}: {n} jobs", flush=True)
        except urllib.error.HTTPError as x:
            print(f"PROBE try{attempt} {x.code} {h.split('.')[1]} {e} retry-after={x.headers.get('Retry-After')}", flush=True)
            failed.append((h, t, s, e))
        except Exception as x:
            print(f"PROBE try{attempt} ERR {e} {x}", flush=True); failed.append((h, t, s, e))
        time.sleep(4)
    todo = failed
    if attempt == 1 and todo:
        time.sleep(240)
print("PROBE still refused:", len(todo), [x[3] for x in todo])
