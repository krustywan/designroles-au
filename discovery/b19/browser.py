"""Real-browser check: open each careers page in headless Chromium, let the jobs load, click through to
a jobs list if needed, and record which hiring platforms the page and its network requests point to.
Prints one compact line per employer, prefixed BROWSER."""
import csv, json, re, sys, urllib.parse
sys.path.insert(0, "discovery")
from probe import SIGS
from playwright.sync_api import sync_playwright

EXTRA = {
    "pinpoint": r"([\w-]+)\.pinpointhq\.com",
    "breezy": r"([\w-]+)\.breezy\.hr",
    "trakstar": r"([\w-]+)\.hire\.trakstar\.com",
    "jobadder2": r"(clientapps\.jobadder\.com/[\w/-]+|jobadder\.com/[\w/-]+)",
    "recruitee": r"([\w-]+)\.recruitee\.com",
    "personio": r"([\w-]+)\.jobs\.personio\.\w+",
    "comeet": r"(comeet\.(?:co|com)/jobs/[\w/.-]+)",
    "jazzhr": r"([\w-]+)\.applytojob\.com",
    "rippling": r"(ats\.rippling\.com/[\w-]+)",
    "gem": r"(jobs\.gem\.com/[\w-]+)",
    "dover": r"(app\.dover\.(?:io|com)/[\w/-]+)",
    "workday_any": r"([\w-]+\.wd\d+\.myworkdayjobs\.com/[\w/-]+)",
    "seek": r"(seek\.com\.au/[\w/-]*(?:job|companies)[\w/-]*)",
    "linkedin_jobs": r"(linkedin\.com/(?:jobs|company/[\w-]+/jobs)[\w/?=-]*)",
    "adlogic": r"(adlogic\.com\.au)",
    "humanforce": r"(humanforce\.com|livehire\.com)",
    "eh_jobs": r"(jobs\.employmenthero\.com/[\w/-]+|employmenthero\.com/jobs/[\w/-]+)",
    "hrmates": r"([\w-]+\.hrmates\.com\.au)",
    "springboard": r"(springboard\.com\.au|sb\d*\.springboard)",
    "mercury": r"(mercury\.com\.au|mercuryrecruit)",
    "beamery": r"(flows\.beamery\.com/[\w/-]+)",
}
ALL = dict(SIGS)
ALL.update({k: re.compile(v, re.I) for k, v in EXTRA.items()})
JOBLINK = re.compile(r"/jobs?/|/job-|/position|/vacanc|/opening|/careers?/[\w-]+-\d|jobid|job_id|requisition", re.I)
CLICK = re.compile(r"(search|view|see|browse|explore|find|current|open)\s*(all\s*)?(jobs|roles|positions|opportunities|vacancies|openings)|"
                   r"job (search|openings)|career opportunities|join (us|our team)|we.re hiring|open roles|^careers?$|work with us|work at", re.I)
SKIP_HOSTS = re.compile(r"google|gstatic|doubleclick|facebook|hotjar|segment|cloudflare|jsdelivr|typekit|fonts\.|newrelic|"
                        r"sentry|optimizely|clarity\.ms|tiktok|linkedin\.com/px|bing|adobedtm|demdex|cookielaw|onetrust|"
                        r"youtube|vimeo|twitter|pinterest|snap|cdn\.|intercom|hubspot|wistia|algolia|mouseflow|tealium", re.I)


def scan(blob, found):
    for name, rx in ALL.items():
        if name in found:
            continue
        m = rx.search(blob)
        if m:
            found[name] = m.group(0)[:120]


def run(rows):
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                                       "Chrome/131.0 Safari/537.36", locale="en-AU", viewport={"width": 1366, "height": 900})
        for r in rows:
            watch = re.compile(r.get("watch") or "x^", re.I)
            reqs, found, hosts, status, title, joblinks, err = [], {}, {}, None, "", set(), ""
            page = ctx.new_page()
            page.on("request", lambda q: reqs.append(q.url))
            try:
                resp = page.goto(r["start"], wait_until="domcontentloaded", timeout=30000)
                status = resp.status if resp else None
                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    pass
                page.wait_for_timeout(2500)
                for step in range(3):
                    htmls = page.content()
                    for fr in page.frames[1:]:
                        try:
                            htmls += fr.url + " " + fr.content()
                        except Exception:
                            pass
                    scan(page.url + " " + htmls + " " + " ".join(reqs), found)
                    hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => [e.href, (e.innerText||'').trim().slice(0,60)])")
                    for h, t in hrefs:
                        if JOBLINK.search(h) and not re.search(r"seek|linkedin|indeed|glassdoor", h, re.I):
                            joblinks.add(h)
                    strong = [k for k in found if k not in ("seek", "linkedin_jobs", "successfactors", "phenom")]
                    if strong or step == 2:
                        break
                    target = None
                    for h, t in hrefs:
                        if CLICK.search(t) or re.search(r"(jobs|careers|vacancies|openings|opportunities)/?(\?|$)", h, re.I):
                            if h.rstrip("/") != page.url.rstrip("/") and h.startswith("http"):
                                target = h
                                break
                    if not target:
                        break
                    page.goto(target, wait_until="domcontentloaded", timeout=30000)
                    try:
                        page.wait_for_load_state("networkidle", timeout=15000)
                    except Exception:
                        pass
                    page.wait_for_timeout(2500)
                title = (page.title() or "")[:50]
            except Exception as e:
                err = f"{type(e).__name__}: {str(e).splitlines()[0][:80]}"
            own = r["domain"].split(".")[0]
            for u in reqs:
                h = urllib.parse.urlparse(u).netloc
                if h and own not in h and not SKIP_HOSTS.search(h):
                    hosts[h] = hosts.get(h, 0) + 1
            seenw = []
            for u in reqs:
                if watch.search(u) and u[:160] not in seenw:
                    seenw.append(u[:160])
            try:
                for h, t in page.eval_on_selector_all("a[href], iframe[src]", "els => els.map(e => [e.href||e.src, (e.innerText||'').trim().slice(0,40)])"):
                    if watch.search(h) and h[:160] not in seenw:
                        seenw.append(h[:160])
            except Exception:
                pass
            top = sorted(hosts, key=lambda h: -hosts[h])[:6]
            print("BROWSER " + json.dumps(dict(name=r["name"], status=status, final=page.url[:100] if not err else "",
                                                title=title, found=found, jobs=len(joblinks),
                                                sample=sorted(joblinks)[:3], hosts=top, err=err, watch=[w for w in seenw if not re.search(r'\.(css|js|png|svg|woff2?|gif|jpe?g)(\?|$)', w)][:15])), flush=True)
            page.close()
        b.close()


if __name__ == "__main__":
    run(list(csv.DictReader(open(sys.argv[1]))))
