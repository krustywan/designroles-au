import sys, re, json, urllib.request; sys.path.insert(0,".")
import connectors as C
real=C.candidate; C.candidate=lambda t: True
T=[("nearmap",lambda:C.greenhouse("nearmap","Nearmap")),("hipages",lambda:C.greenhouse("hipagesgroup","hipages")),
("prezzee",lambda:C.greenhouse("prezzee","Prezzee")),("wgac",lambda:C.greenhouse("whogivesacrap","Who Gives A Crap")),
("koala",lambda:C.teamtailor("koala-1743644840.teamtailor.com","Koala")),("lyka",lambda:C.workable("lyka","Lyka")),
("finder",lambda:C.workable("finder","Finder")),("papergiant",lambda:C.workable("papergiant","Paper Giant")),("mamamia",lambda:C.workable("mamamia","Mamamia")),
("leonardo",lambda:C.ashby("leonardo.ai","Leonardo.Ai")),("csiro",lambda:C.sf_classic("career10.successfactors.com","CSIRO","CSIRO")),
("harrison-bamboo",lambda:C.bamboohr("harrisonai","Harrison.ai"))]
for g in ["guardiannewsmedia","guardiannews","theguardian","guardianmedia","guardianaustralia","gnm"]:
    T.append(("guardian-"+g,lambda g=g:C.greenhouse(g,"Guardian Australia")))
for n,f in T:
    try:
        js=list(f()); print("R",n,len(js),"design",[j["title"][:40] for j in js if real(j["title"])][:4],"| locs",list({(j.get("location") or "")[:22] for j in js})[:4],flush=True)
    except Exception as e: print("R",n,"ERR",repr(e)[:100],flush=True)
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20) as r: return r.status,r.geturl(),r.read(800000).decode("utf8","ignore")
    except urllib.error.HTTPError as e: return e.code,u,""
    except Exception as e: return type(e).__name__,u,""
RX=r"(?:greenhouse\.io/[\w/?=-]+|lever\.co/[\w.-]+|ashbyhq\.com/[\w.-]+|workable\.com/[\w-]+|teamtailor\.com|smartrecruiters\.com/[\w-]+|myworkdayjobs\.com/[\w/-]+|pageuppeople\.com/\d+/\w+|jobadder\.com[\w/?=.-]{0,40}|employmenthero\.com/jobs/organisations/[\w-]+|livehire\.com/[\w/-]+|successfactors\.[\w./?=&;-]{0,60}|oraclecloud\.com[\w/.-]{0,60}|nga\.net\.au[\w/.?=-]{0,40}|elmotalent\.com\.au|dayforcehcm\.com/[\w/-]+|csod\.com|icims\.com|bigredsky|adlogic|scouttalent|martianlogic|myrecruitmentplus|expr3ss|applynow\.net\.au|humanforce|workforcehq|careers\.pageup|eightfold|avature|phenom|pinpointhq|breezy\.hr|trakstar|recruitee|personio|rippling|jobvite|jazzhr|bamboohr\.com)"
for u in ["https://careers.bendigobank.com.au/","https://www.ing.com.au/careers.html","https://www.unisuper.com.au/about-us/careers","https://www.cbussuper.com.au/about-us/careers","https://www.go1.com/careers","https://www.meandu.com/careers","https://linktr.ee/about/careers","https://hellostake.com/au/careers","https://www.davidjones.com/careers","https://workwithus.theguardian.com/","https://www.thinkplaceglobal.com/careers/","https://www.humaan.com/careers","https://www.spaceship.com.au/careers/","https://careers.publicisgroupe.com/jobs","https://www.uts.edu.au/about/careers-uts","https://www.uts.edu.au/staff/working-uts","https://www.liquidinteractive.com.au/careers","https://www.wisetechglobal.com/careers/join-us/","https://www.officeworks.com.au/careers","https://careers.officeworks.com.au/","https://www.ubank.com.au/careers","https://aware.com.au/careers","https://www.aware.com.au/about-us/careers","https://www.adorebeauty.com.au/pages/careers","https://www.domain.com.au/group/careers","https://www.mamamia.com.au/work-with-us/"]:
    s,f,p=get(u); print("L",s,f[:60],sorted(set(re.findall(RX,p,re.I)))[:6],flush=True)
