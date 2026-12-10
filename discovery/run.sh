#!/usr/bin/env bash
python3 - <<'PY'
import re, json, urllib.request
import connectors as C
real=C.candidate; C.candidate=lambda t: True
for n,f in [("heidi",lambda:C.ashby("heidihealth.com.au","Heidi Health")),("heidi2",lambda:C.ashby("heidihealth","Heidi Health")),("petcircle",lambda:C.teamtailor("petcircle-1744336448.teamtailor.com","Pet Circle"))]:
    try: js=list(f()); print("R",n,len(js),[j["title"][:50] for j in js if real(j["title"])][:6])
    except Exception as e: print("R",n,"ERR",repr(e)[:120])
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
g=lambda u,h={}: urllib.request.urlopen(urllib.request.Request(u,headers={**UA,**h}),timeout=30).read().decode("utf8","ignore")
try:
    b=g("https://www.teachershealth.com.au/about-us/careers/current-opportunities/")
    i=b.find("jobadder"); print("TH", re.sub(r"\s+"," ",b[max(0,i-600):i+400])[:1000])
    print("THKEY", re.findall(r'(?:key|boardId|board_id)["\']?\s*[:=]\s*["\']?([A-Za-z0-9_-]{6,})',b)[:5])
except Exception as e: print("TH ERR",e)
try:
    js=g("https://apps.jobadder.com/widgets/v1/jobs.min.js"); print("JS", sorted(set(re.findall(r'["\'`]((?:https?:)?//[a-z0-9.-]*jobadder[^"\'`]{0,80})["\'`]',js)))[:10], sorted(set(re.findall(r'["\'`](/[a-z0-9/{}$._-]{3,60})["\'`]',js)))[:25])
except Exception as e: print("JS ERR",e)
PY
