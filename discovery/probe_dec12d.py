import sys; sys.path.insert(0,".")
import run, tagger as T
NEW=("greenhouse/nearmap","greenhouse/hipagesgroup","greenhouse/prezzee","greenhouse/whogivesacrap","teamtailor/koala","workable/lyka","workable/finder","workable/papergiant","workable/mamamia","ashby/leonardo.ai","sf-classic/CSIRO","sf-classic/bendigoand")
for name,sec,fn in run.tasks():
    if not name.startswith(NEW): continue
    try:
        js=list(fn()); keep=[j["title"][:40] for j in js if T.discipline(j["title"],j["description"]) and T.in_scope_location(j["location"],j.get("workplace",""),j["description"])]
        print("OK",name,"candidates",len(js),"kept",len(keep),keep[:3],flush=True)
    except Exception as e: print("FAIL",name,repr(e)[:120],flush=True)
