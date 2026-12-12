"""Second pass: list job-platform-looking hosts linked from careers pages, and try more platforms by name."""
import re, json, urllib.request, urllib.parse, concurrent.futures as cf
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36","Accept":"text/html,*/*"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20) as r: return r.status, r.geturl(), r.read(800000).decode("utf8","ignore")
    except urllib.error.HTTPError as e: return e.code,u,""
    except Exception as e: return type(e).__name__,u,""
SKIP=re.compile(r"google|facebook|linkedin|twitter|x\.com|instagram|youtube|gstatic|cloudflare|jsdelivr|fonts|hotjar|doubleclick|tiktok|cookie|onetrust|w3\.org|schema\.org|apple\.com|vimeo|wistia|segment|sentry|hubspot|intercom|optimizely|newrelic|typekit|cdn\.|bing|clarity|pinterest|gtm|wp\.com|gravatar|adobe|zendesk|trustpilot|imgix|contentful|sanity|webflow|framer|unpkg|polyfill",re.I)
PAGES={
"Linktree":["https://linktr.ee/s/careers","https://linktr.ee/s/about"],
"Finder":["https://www.finder.com.au/careers","https://www.finder.com.au/about/careers"],
"WiseTech Global":["https://www.wisetechglobal.com/careers/","https://careers.wisetechglobal.com/"],
"Go1":["https://www.go1.com/careers","https://www.go1.com/about/careers"],
"me&u":["https://www.meandu.com/careers","https://www.meandu.com/en-au/careers"],
"Lendi":["https://www.lendi.com.au/careers/","https://www.lendigroup.com.au/careers"],
"David Jones":["https://careers.davidjones.com/","https://www.davidjones.com/careers"],
"ING Australia":["https://www.ing.com.au/careers.html","https://careers.ing.com.au/"],
"Bendigo and Adelaide Bank":["https://www.bendigoadelaide.com.au/careers/","https://www.bendigobank.com.au/careers/"],
"Stake":["https://hellostake.com/au/careers","https://hellostake.com/careers"],
"Cbus":["https://www.cbussuper.com.au/about-us/careers","https://www.cbussuper.com.au/careers"],
"UniSuper":["https://www.unisuper.com.au/about-us/careers","https://www.unisuper.com.au/careers"],
"Paper Giant":["https://www.papergiant.net/careers","https://www.papergiant.net/join-us"],
"ThinkPlace":["https://www.thinkplaceglobal.com/careers","https://www.thinkplaceglobal.com/join-us"],
"Liquid Interactive":["https://www.liquidinteractive.com.au/careers","https://www.liquidinteractive.com.au/careers/"],
"Humaan":["https://humaan.com/careers/","https://humaan.com/jobs/"],
"Publicis Sapient":["https://careers.publicissapient.com/","https://careers.publicissapient.com/job-search"],
"Guardian Australia":["https://workforus.theguardian.com/","https://workforus.theguardian.com/locations/australia/"],
"UTS":["https://www.uts.edu.au/about/work-uts","https://www.uts.edu.au/about/work-uts/current-vacancies"],
"CSIRO":["https://www.csiro.au/en/careers","https://jobs.csiro.au/"],
"Officeworks":["https://careers.officeworks.com.au/","https://www.officeworks.com.au/shop/officeworks/content/careers"],
"Adore Beauty":["https://www.adorebeauty.com.au/careers","https://careers.adorebeauty.com.au/"],
"Aware Super":["https://aware.com.au/about-us/careers","https://careers.aware.com.au/"],
"Mamamia":["https://www.mamamia.com.au/careers/","https://mamamia.com.au/jobs/"],
"Spaceship":["https://www.spaceship.com.au/careers/"],
"Prezzee":["https://www.prezzee.com.au/careers"],
"Domain":["https://careers.domain.com.au/","https://www.domain.com.au/group/careers/"],
"Aesop":["https://careers.aesop.com/","https://www.aesop.com/au/r/careers"],
"Temple & Webster":["https://careers.templeandwebster.com.au/"],
"QUT":["https://www.qut.edu.au/about/careers-at-qut","https://jobs.qut.edu.au/"],
"Leonardo.Ai":["https://jobs.ashbyhq.com/leonardo.ai"],
"Harrison.ai":["https://jobs.lever.co/harrison","https://harrison.ai/careers/"],
"Annalise.ai":["https://annalise.ai/careers/"],
}
def one(item):
    name,us=item; out=[]
    for u in us:
        s,f,p=get(u); hosts=set()
        for h in re.findall(r'(?:href|src|action)=["\'](https?://[^"\'\s>]+)',p):
            n=urllib.parse.urlparse(h).netloc
            if n and not SKIP.search(n) and not any(x in n for x in name.lower().replace(" ","").split("&")): hosts.add(h[:80] if re.search(r"job|career|apply|talent|recruit|hire|vacanc",h,re.I) else n)
        hints=sorted(set(re.findall(r"(?:greenhouse|lever\.co|ashbyhq|workable|teamtailor|smartrecruiters|myworkdayjobs|pageuppeople|jobadder|employmenthero|livehire|bamboohr|personio|recruitee|breezy|pinpointhq|rippling|dover|icims|successfactors|jobs2web|oraclecloud|taleo|nga\.net|elmotalent|dayforce|scouttalent|applynow|jobvite|eightfold|avature|phenom|csod|workforcehq|humanforce|bigredsky|adlogic|expr3ss|martianlogic|myrecruitmentplus|cvmail|careerhub)[\w./?=-]{0,60}",p,re.I)))[:6]
        out.append(f"{s} {f[:60]} hints={hints} hosts={sorted(hosts)[:8]}")
    return name,out
with cf.ThreadPoolExecutor(8) as ex:
    for n,o in ex.map(one,PAGES.items()):
        for l in o: print("H",n,"|",l[:600],flush=True)
# more platforms by name
def j(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=15) as r: return r.status, r.read(3000).decode("utf8","ignore")
    except urllib.error.HTTPError as e: return e.code,""
    except Exception as e: return type(e).__name__,""
T={"linktree":"Linktree","finder":"Finder","go1":"Go1","meandu":"me&u","lendi":"Lendi","stake":"Stake","hellostake":"Stake","humaan":"Humaan","papergiant":"Paper Giant","thinkplace":"ThinkPlace","liquidinteractive":"Liquid Interactive","spaceship":"Spaceship","prezzee":"Prezzee","mamamia":"Mamamia","adorebeauty":"Adore Beauty","leonardoai":"Leonardo","harrisonai":"Harrison","annalise":"Annalise","templeandwebster":"T&W","wisetechglobal":"WiseTech","domain":"Domain","aesop":"Aesop"}
for t,n in T.items():
    for u in [f"https://apply.workable.com/api/v1/widget/accounts/{t}",f"https://{t}.recruitee.com/api/offers/",f"https://{t}.teamtailor.com/jobs",f"https://{t}.bamboohr.com/careers/list",f"https://{t}.breezy.hr/json",f"https://{t}.pinpointhq.com/postings.json",f"https://{t}.jobs.personio.com/xml",f"https://api.lever.co/v0/postings/{t}?mode=json",f"https://jobs.ashbyhq.com/api/non-user-graphql"]:
        if "graphql" in u: continue
        s,b=j(u)
        if s==200 and len(b)>50 and "404" not in b[:200]: print("T",n,u[:70],b[:120].replace("\n"," "),flush=True)
# CSIRO + Liquid ashby detail
for u in ["https://api.ashbyhq.com/posting-api/job-board/liquid","https://boards-api.greenhouse.io/v1/boards/spaceship/jobs"]:
    s,b=j(u); print("D",u[-50:],s,b[:400].replace("\n"," "))
