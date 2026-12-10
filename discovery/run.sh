#!/usr/bin/env bash
python3 - <<'PY'
import re, json, urllib.request, urllib.parse
import connectors as C, tagger as T
for n,f in [("heidi",lambda:C.ashby("heidihealth.com.au","Heidi Health")),("cba",lambda:C.workday("cba.wd3.myworkdayjobs.com","cba","CommBank_Careers","Commonwealth Bank"))]:
    try: js=list(f()); print("R",n,len(js),[(j["title"][:50], T.discipline(j["title"], j.get("description",""))) for j in js][:8])
    except Exception as e: print("R",n,"ERR",repr(e)[:150])
b=json.loads(urllib.request.urlopen("https://api.ashbyhq.com/posting-api/job-board/heidihealth.com.au").read())
print("H", [j["title"] for j in b["jobs"] if "8f350323" in j.get("jobUrl","") or "8f350323" in j.get("id","")])
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36","Referer":"https://www.teachershealth.com.au/","Accept":"*/*"}
k="AU6_rjwyqr2knlrejhrecbb6znynry"
for u in [f"https://apps.jobadder.com/widgets/v1/jobs?key={k}",f"https://apps.jobadder.com/widgets/v1/{k}/jobs",f"https://apps.jobadder.com/widgets/v1/jobs/{k}",f"https://apps.jobadder.com/widgets/{k}/jobs",f"https://apps.jobadder.com/widgets/v1/jobs?key={k}&callback=cb",f"https://apps.jobadder.com/widgets/v1/jobs/list?key={k}",f"https://apps.jobadder.com/widgets/v1/jobs/933115?key={k}"]:
    try: r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20); b=r.read().decode("utf8","ignore"); print("JA",u[33:90],r.status,len(b),re.sub(r"\s+"," ",b[:250]))
    except Exception as e: print("JA",u[33:90],"ERR",e)
js=urllib.request.urlopen(urllib.request.Request("https://apps.jobadder.com/widgets/v1/jobs.min.js",headers=UA)).read().decode()
for m in re.finditer(r'_baseUrl|\.ajax|getJSON|url\s*:', js):
    print("JS", re.sub(r"\s+"," ",js[max(0,m.start()-80):m.start()+160])); 
PY
