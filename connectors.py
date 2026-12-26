"""Connectors: one per hiring platform. Each yields raw job dicts in a common shape.

Raw shape:
  source, source_id, employer, title, url, location, description (text),
  posted (ISO date or ''), employment_type, workplace, salary_text, remote_flag
"""
import hashlib, json, re, time, html, os, datetime, urllib.request, urllib.parse, urllib.error
import xml.etree.ElementTree as ET
import email.utils

UA = {"User-Agent": "DesignRolesAU-prototype/0.1 (design job aggregator; polite daily crawl)"}
DELAY = 0.6  # seconds between requests to the same platform


def get(url, data=None, headers=None, timeout=25, tries=4):
    h = dict(UA)
    if headers:
        h.update(headers)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and i < tries - 1:
                wait = e.headers.get("Retry-After") if e.headers else None
                time.sleep(min(int(wait), 120) if wait and wait.isdigit() else 20 * (i + 1))
                continue
            raise
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def get_json(url, **kw):
    return json.loads(get(url, **kw))


def strip_html(s):
    if not s:
        return ""
    s = re.sub(r"(?i)<(br|/p|/li|/h\d|/div)[^>]*>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\xa0]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()



def jsonld_job(page):
    """Extract a schema.org JobPosting from a page, if present."""
    for blob in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page, re.S):
        try:
            d = json.loads(blob.strip())
        except Exception:
            continue
        for x in (d if isinstance(d, list) else d.get("@graph", [d])):
            if isinstance(x, dict) and x.get("@type") == "JobPosting":
                locs = x.get("jobLocation") or []
                locs = locs if isinstance(locs, list) else [locs]
                place = []
                for l in locs:
                    a = (l or {}).get("address") or {}
                    if isinstance(a, dict):
                        place.append(", ".join(v for v in [a.get("addressLocality"), a.get("addressRegion"), a.get("addressCountry") if isinstance(a.get("addressCountry"), str) else ""] if v))
                sal = ""
                bs = x.get("baseSalary") or {}
                v = (bs.get("value") or {}) if isinstance(bs, dict) else {}
                if isinstance(v, dict) and (v.get("minValue") or v.get("value")):
                    sal = f"${v.get('minValue') or v.get('value')} - ${v.get('maxValue') or v.get('value')} per {str(v.get('unitText','year')).lower()}"
                et = x.get("employmentType") or ""
                org = x.get("hiringOrganization") or {}
                return dict(employer=html.unescape(org.get("name", "")) if isinstance(org, dict) else "",
                            title=html.unescape(x.get("title", "")), description=strip_html(html.unescape(x.get("description", ""))),
                            posted=(x.get("datePosted") or "")[:10], location="; ".join(p for p in place if p),
                            employment_type=", ".join(et) if isinstance(et, list) else et, salary_text=sal,
                            workplace="Remote" if x.get("jobLocationType") == "TELECOMMUTE" else "")
    return None


# Broad title pre-filter so we only fetch details for plausible roles (keeps traffic light).
CANDIDATE = re.compile(
    r"design|\bux\b|\bui\b|user experience|customer experience|\bcx\b|research|"
    r"content strateg|content (?:&|and) (?:ai )?knowledge|ux writ|experience architect|human[- ]centred|human[- ]centered|"
    r"service design|insight|usability|interaction|creative|visual|brand|motion|illustrat|"
    r"accessibility|a11y|wcag|journey|inclusive|improvement|behavioural|behavioral|human factors|proposition|"
    r"product discovery|experience strateg|content ?op|engagement strateg|customer strateg|customer listening|voice of (the )?customer|venture",
    re.I,
)


def candidate(title):
    return bool(CANDIDATE.search(title or ""))


# ---------------- Greenhouse ----------------
def greenhouse(token, employer):
    d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true")
    for j in d.get("jobs", []):
        if not candidate(j.get("title")):
            continue
        yield dict(
            source="greenhouse", source_id=f"gh-{token}-{j['id']}", employer=employer,
            title=j.get("title", ""), url=j.get("absolute_url", ""),
            location=(j.get("location") or {}).get("name", ""),
            description=strip_html(html.unescape(j.get("content", ""))),
            posted=(j.get("updated_at") or "")[:10], employment_type="", workplace="",
            salary_text="", remote_flag=None,
        )


# ---------------- Lever ----------------
def lever(token, employer):
    d = get_json(f"https://api.lever.co/v0/postings/{token}?mode=json")
    for j in d:
        if not candidate(j.get("text")):
            continue
        cat = j.get("categories") or {}
        sal = j.get("salaryRange") or {}
        sal_text = ""
        if sal.get("min"):
            sal_text = f"{sal.get('currency','')} {sal.get('min')} - {sal.get('max')} {sal.get('interval','')}"
        yield dict(
            source="lever", source_id=f"lv-{token}-{j['id']}", employer=employer,
            title=j.get("text", ""), url=j.get("hostedUrl", ""),
            location=cat.get("location", "") or ", ".join(cat.get("allLocations") or []),
            description=j.get("descriptionPlain", "") + "\n" + strip_html(" ".join(
                (l.get("content") or "") for l in (j.get("lists") or []))),
            posted=time.strftime("%Y-%m-%d", time.gmtime((j.get("createdAt") or 0) / 1000)),
            employment_type=cat.get("commitment", ""), workplace=j.get("workplaceType", ""),
            salary_text=sal_text, remote_flag=None,
        )



# ---------------- Gem ----------------
def gem(board, employer):
    """Gem job boards (jobs.gem.com/<board>). Public JSON list, same shape as Greenhouse's."""
    d = get_json(f"https://api.gem.com/job_board/v0/{board}/job_posts/")
    for j in d if isinstance(d, list) else d.get("job_posts", d.get("jobs", [])):
        title = (j.get("title") or "").strip()
        if not candidate(title):
            continue
        loc = j.get("location") or {}
        loc = loc.get("name", "") if isinstance(loc, dict) else str(loc)
        offices = [o.get("name", "") for o in (j.get("offices") or []) if isinstance(o, dict)]
        yield dict(
            source="gem", source_id=f"gem-{board}-{j.get('id') or j.get('absolute_url', '').rsplit('/', 1)[-1]}",
            employer=employer, title=title, url=j.get("absolute_url", ""),
            location=loc or "; ".join(o for o in offices if o),
            description=strip_html(html.unescape(j.get("content") or "")),
            posted=(j.get("updated_at") or j.get("first_published_at") or "")[:10], employment_type=(j.get("employment_type") or ""),
            workplace=(j.get("location_type") or ""), salary_text="", remote_flag=None,
        )


# ---------------- JobAdder ----------------
def _jobadder_call(action, key, page, **params):
    q = urllib.parse.urlencode(dict(callback="cb", key=key, **params))
    raw = get(f"https://apps.jobadder.com/widgets/V1/Jobs/{action}?{q}", headers={"Referer": page}).decode("utf8", "ignore")
    m = re.search(r"cb\((.*)\)\s*;?\s*$", raw, re.S)
    body = m.group(1).strip() if m else raw
    try:
        return json.loads(body) if body.startswith('"') else body
    except ValueError:
        return body


def jobadder(key, page, employer):
    """Careers pages that embed the JobAdder jobs widget (Cbus, ubank, Curtin). key is the widget key in the page's
    RenderJobList request; page is the careers page, used as the link back (with ?ja-job=<id>) and as the Referer."""
    listing = _jobadder_call("RenderJobList", key, page, jobsPerPage=500, showHeader="false")
    for block in re.split(r'<div class="job(?: alt)?">', listing)[1:]:
        m = re.search(r'data-job-id="(\d+)"[^>]*title="([^"]*)"', block)
        if not m:
            continue
        jid, title = m.group(1), html.unescape(m.group(2)).strip()
        if not candidate(title):
            continue
        tags = [html.unescape(t).strip() for t in re.findall(r"<li[^>]*>\s*([^<]+?)\s*</li>", block)]
        summary = strip_html((re.search(r'<p class="summary">(.*?)</p>', block, re.S) or [None, ""])[1])
        date = (re.search(r'date-posted">\s*(\d{1,2})/(\d{1,2})/(\d{4})', block))
        posted = f"{date.group(3)}-{int(date.group(2)):02d}-{int(date.group(1)):02d}" if date else ""
        desc = summary
        try:
            time.sleep(DELAY)
            d = _jobadder_call("RenderJobDetails", key, page, jobId=jid)
            if isinstance(d, str) and len(strip_html(d)) > len(summary):
                desc = strip_html(d)
        except Exception:
            pass
        loc = place_from_text(" ".join(tags)) or place_from_text(summary + " " + desc) or "Australia"
        etype = next((t for t in tags if re.search(r"full|part|contract|casual|permanent|temp", t, re.I)), "")
        yield dict(source="jobadder", source_id=f"ja-{key[:12]}-{jid}", employer=employer, title=title,
                   url=f"{page}{'&' if '?' in page else '?'}ja-job={jid}", location=loc, description=desc, posted=posted,
                   employment_type=etype, workplace="", salary_text="", remote_flag=None)

# ---------------- Ashby ----------------
def ashby(token, employer):
    d = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=true")
    for j in d.get("jobs", []):
        if not candidate(j.get("title")):
            continue
        comp = (j.get("compensation") or {}).get("compensationTierSummary") or ""
        locs = [j.get("location", "")] + [
            (s.get("location") or "") for s in (j.get("secondaryLocations") or [])]
        yield dict(
            source="ashby", source_id=f"ab-{token}-{j.get('id')}", employer=employer,
            title=j.get("title", ""), url=j.get("jobUrl", ""),
            location="; ".join([l for l in locs if l]),
            description=j.get("descriptionPlain", "") or strip_html(j.get("descriptionHtml", "")),
            posted=(j.get("publishedAt") or "")[:10], employment_type=j.get("employmentType", ""),
            workplace=j.get("workplaceType", "") or ("Remote" if j.get("isRemote") else ""),
            salary_text=comp, remote_flag=j.get("isRemote"),
        )


# ---------------- SmartRecruiters ----------------
def smartrecruiters(company, employer):
    offset = 0
    while True:
        d = get_json(f"https://api.smartrecruiters.com/v1/companies/{company}/postings?country=au&limit=100&offset={offset}")
        content = d.get("content", [])
        for j in content:
            if not candidate(j.get("name")):
                continue
            time.sleep(DELAY)
            try:
                det = get_json(f"https://api.smartrecruiters.com/v1/companies/{company}/postings/{j['id']}")
            except Exception:
                det = {}
            secs = ((det.get("jobAd") or {}).get("sections") or {})
            desc = "\n".join(strip_html((secs.get(k) or {}).get("text", "")) for k in
                             ("companyDescription", "jobDescription", "qualifications", "additionalInformation"))
            loc = j.get("location") or {}
            yield dict(
                source="smartrecruiters", source_id=f"sr-{company}-{j['id']}", employer=employer,
                title=j.get("name", ""),
                url=det.get("postingUrl") or f"https://jobs.smartrecruiters.com/{company}/{j['id']}",
                location=", ".join(x for x in [loc.get("city"), loc.get("region"), loc.get("country", "").upper()] if x),
                description=desc, posted=(j.get("releasedDate") or "")[:10],
                employment_type=(j.get("typeOfEmployment") or {}).get("label", ""),
                workplace="Remote" if loc.get("remote") else ("Hybrid" if loc.get("hybrid") else ""),
                salary_text="", remote_flag=loc.get("remote"),
            )
        offset += 100
        if offset >= d.get("totalFound", 0):
            break
        time.sleep(DELAY)


# ---------------- PageUp (RSS) ----------------
NS = {"job": "http://pageuppeople.com/"}


def pageup(pid, brand, employer, base="https://careers.pageuppeople.com"):
    raw = get(f"{base}/{pid}/{brand}/en/rss")
    root = ET.fromstring(raw)
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        if not candidate(title):
            continue
        desc = (it.findtext("description") or "") + "\n" + strip_html(it.findtext("job:description", "", NS))
        pub = it.findtext("pubDate") or ""
        try:
            posted = time.strftime("%Y-%m-%d", time.strptime(pub[:16], "%a, %d %b %Y"))
        except Exception:
            posted = ""
        yield dict(
            source="pageup", source_id=f"pu-{pid}-{it.findtext('job:refNo', '', NS)}", employer=employer,
            title=title, url=it.findtext("link") or "", apply_url=it.findtext("job:applyLink", "", NS),
            location=it.findtext("job:location", "", NS),
            description=strip_html(desc), posted=posted,
            employment_type=it.findtext("job:workType", "", NS), workplace="",
            salary_text="", remote_flag=None,
        )


# ---------------- WA Government (search.jobs.wa.gov.au) ----------------
WA_QUERIES = ["designer", "user experience", "service design", "customer experience", "UX",
              "researcher", "human centred", "content design", "digital experience", "design lead"]


def wa_gov():
    seen = set()
    for q in WA_QUERIES:
        for page in (1, 2, 3):
            url = "https://search.jobs.wa.gov.au/en/jobs/search?" + urllib.parse.urlencode({"query": q, "page": page})
            h = get(url).decode("utf8", "ignore")
            cards = h.split('class="card job-search-results-card"')[1:]
            if not cards:
                break
            for c in cards:
                m = re.search(r'href="(https://search\.jobs\.wa\.gov\.au/jobs/[^"]+)">([^<]+)</a>', c)
                if not m:
                    continue
                link, title = m.group(1), html.unescape(m.group(2)).strip()
                if link in seen or not candidate(title):
                    continue
                seen.add(link)
                def span(cls):
                    mm = re.search(r'job-component-%s".*?<span[^>]*>\s*(.*?)\s*</span>' % cls, c, re.S)
                    return html.unescape(re.sub(r"<[^>]+>", "", mm.group(1))).strip() if mm else ""
                yield dict(
                    source="wa-gov", source_id="wa-" + link.rsplit("/", 1)[-1], employer=span("department") or "WA Government",
                    title=title, url=link, location=span("location") or "WA",
                    description="", posted="", employment_type=span("employment-type"), workplace="",
                    salary_text=span("salary") or span("level"), remote_flag=None, _needs_detail=True,
                )
            time.sleep(DELAY)


def wa_gov_detail(job):
    h = get(job["url"]).decode("utf8", "ignore")
    m = re.search(r'<div class="[^"]*job-description[^"]*"[^>]*>(.*?)</section>', h, re.S) or \
        re.search(r'<main[^>]*>(.*?)</main>', h, re.S)
    job["description"] = strip_html(m.group(1))[:12000] if m else ""
    sal = re.search(r"\$\s?\d{2,3}[,\d]*(?:\s*(?:-|–|to)\s*\$\s?\d{2,3}[,\d]*)?(?:\s*(?:pa|p\.a\.|per annum))?", job["description"])
    if sal:
        job["salary_text"] = sal.group(0)
    loc = re.search(r"job-component-location.*?<span[^>]*>\s*(.*?)\s*</span>", h, re.S)
    if loc:
        job["location"] = strip_html(loc.group(1))
    return job


# ---------------- Remotive (remote; keep only AU/APAC/worldwide-eligible) ----------------
def remotive():
    d = get_json("https://remotive.com/api/remote-jobs?category=design")
    for j in d.get("jobs", []):
        loc = j.get("candidate_required_location", "") or ""
        if not re.search(r"australia|apac|asia|oceania|worldwide|anywhere|new zealand", loc, re.I):
            continue
        yield dict(
            source="remotive", source_id=f"rm-{j['id']}", employer=j.get("company_name", ""),
            title=j.get("title", ""), url=j.get("url", ""), location=f"Remote ({loc})",
            description=strip_html(j.get("description", "")), posted=(j.get("publication_date") or "")[:10],
            employment_type=j.get("job_type", ""), workplace="Remote", salary_text=j.get("salary", ""),
            remote_flag=True,
        )


# ---------------- Adzuna (job search API: recruiter ads and boards that block GitHub, e.g. NSW, ACT, Tasmania) ----------------
# Key from developer.adzuna.com, saved as the GitHub secrets ADZUNA_APP_ID and ADZUNA_APP_KEY.
# Adzuna's terms: link to the ad through its redirect_url, and label its roles "Jobs by Adzuna" (the board does this).
# The key allows very few calls (about 25 a month), so run.py only calls Adzuna every few mornings, and each call
# searches several words at once: ADZUNA_QUERIES calls per check, the 50 newest matches each.
ADZUNA_QUERIES = ["designer UX UI", "researcher usability CX accessibility"]   # each line: roles matching ANY of its words
ADZUNA_DAYS = 4         # how far back each check looks (a little more than the gap between checks)
ADZUNA_PAUSE = 2.5      # seconds between calls


AU_CITIES = [("Sydney", "NSW"), ("Melbourne", "VIC"), ("Brisbane", "QLD"), ("Perth", "WA"), ("Adelaide", "SA"),
             ("Canberra", "ACT"), ("Hobart", "TAS"), ("Darwin", "NT"), ("Gold Coast", "QLD"), ("Newcastle", "NSW"),
             ("Geelong", "VIC"), ("Parramatta", "NSW"), ("Wollongong", "NSW"), ("Sunshine Coast", "QLD"), ("Launceston", "TAS")]


NO_PLACE = "Australia · location not stated"   # an Adzuna ad that names no city: say so, rather than look nationwide


def place_from_text(text):
    """When Adzuna gives no real location, the ad's own words often do ("...a Head of Research in Melbourne").
    Returns e.g. "Melbourne, VIC" or "Melbourne, VIC; Sydney, NSW", or "" if no city is named."""
    found = [f"{c}, {s}" for c, s in AU_CITIES if re.search(rf"\b{c}\b", text or "", re.I)]
    return "; ".join(found[:3])


def company_name(n):
    """'Xero Limited' -> 'Xero', 'Acme Pty Ltd' -> 'Acme': the name employers use on their own sites, so duplicates match."""
    return re.sub(r",?\s+(?:pty\.?\s*)?(?:ltd\.?|limited)$|,?\s+pty\.?$", "", (n or "").strip(), flags=re.I).strip()


def adzuna():
    app_id, app_key = os.environ.get("ADZUNA_APP_ID", "").strip(), os.environ.get("ADZUNA_APP_KEY", "").strip()
    if not (app_id and app_key):
        return   # not set up: the source simply finds nothing
    seen = set()
    for words in ADZUNA_QUERIES:
        q = urllib.parse.urlencode({"app_id": app_id, "app_key": app_key, "what_or": words, "results_per_page": 50,
                                    "max_days_old": ADZUNA_DAYS, "sort_by": "date", "content-type": "application/json"})
        d = get_json(f"https://api.adzuna.com/v1/api/jobs/au/search/1?{q}", headers={"Accept": "application/json", "User-Agent": BOT_UA}, tries=1)
        time.sleep(ADZUNA_PAUSE)
        for r in d.get("results") or []:
            title = strip_html(r.get("title", "")).strip()
            rid = str(r.get("id", ""))
            if not rid or rid in seen or not candidate(title):
                continue
            seen.add(rid)
            area = (r.get("location") or {}).get("area") or []
            place = (r.get("location") or {}).get("display_name") or ", ".join(reversed(area[1:]))
            if re.search(r"leigh creek|moorabool", place, re.I) or place.strip().lower() == "australia":
                # Adzuna's stand-in when it doesn't know the place (it isn't where the job is): use the city the ad names
                place = place_from_text(strip_html(r.get("title", "")) + " " + strip_html(r.get("description", "")))
            lo, hi = r.get("salary_min"), r.get("salary_max")
            pay = ""
            if lo and str(r.get("salary_is_predicted", "1")) == "0":   # Adzuna's own salary guesses aren't shown
                pay = f"${int(lo):,}" + (f" - ${int(hi):,}" if hi and hi != lo else "") + " per year"
            yield dict(
                source="adzuna", source_id=f"adz-{rid}", employer=company_name((r.get("company") or {}).get("display_name")),
                title=title, url=r.get("redirect_url", ""), location=(place + ", Australia") if place and "australia" not in place.lower() else (place or NO_PLACE),
                description=strip_html(r.get("description", "")), posted=(r.get("created") or "")[:10],
                employment_type=" ".join(x for x in (r.get("contract_time"), r.get("contract_type")) if x).replace("_", " "),
                workplace="", salary_text=pay, remote_flag=None,
            )


KEYWORDS = ["designer", "design", "user experience", "UX", "researcher", "service design",
            "customer experience", "content design", "CX", "human centred", "experience architect",
            "insights", "improvement", "behavioural", "content operations", "accessibility"]


# ---------------- Workday (public cxs API) ----------------
# Workday employers refused in a row, per Workday server (wd3, wd105...). After 3, we leave that server alone for the day.
# Counted per server because each one limits us separately: wd3 can refuse everything while wd105 answers normally.
WD_BLOCKS = {}


def workday(host, tenant, site, employer):
    server = host.split(".")[1]
    if WD_BLOCKS.get(server, 0) >= 3:
        raise RuntimeError(f"skipped: Workday server {server} is refusing requests today")
    try:
        yield from _workday(host, tenant, site, employer)
        WD_BLOCKS[server] = 0
    except urllib.error.HTTPError as e:
        if e.code == 429:
            WD_BLOCKS[server] = WD_BLOCKS.get(server, 0) + 1
        raise


# Our honest calling card for Workday: still browser-compatible, but says who we are and where to find us.
BOT_UA = "Mozilla/5.0 (compatible; DesignRolesAU/1.0; +https://designroles.au/)"
WD_TERMS = ["design", "UX", "user experience", "research", "content design", "service design",
            "customer experience", "CX", "insights"]
PREV_ROLES = {}   # yesterday's published roles by id, filled in by run.py, so we only open ads that are new


def _workday(host, tenant, site, employer):
    """Small employers: list every posting. Big ones: search for our terms instead, which takes far fewer requests.
    Then open only the ads we haven't seen before; roles already on the board are reused."""
    base = f"https://{host}/wday/cxs/{tenant}/{site}"
    hdr = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": BOT_UA}

    def page(search, offset, facets):
        body = json.dumps({"appliedFacets": facets, "limit": 20, "offset": offset, "searchText": search}).encode()
        d = json.loads(get(base + "/jobs", data=body, headers=hdr, tries=2))
        time.sleep(1.2)
        return d

    facets = {}
    d = page("", 0, facets)
    total = d.get("total", 0)
    if total > 1000:
        # Big global employer: narrow to Australia using the site's own country filter.
        for f in d.get("facets", []):
            for g in [f] + [x for x in f.get("values", []) if "values" in x]:
                for v in g.get("values", []):
                    if (v.get("descriptor") or "").strip().lower() == "australia":
                        facets = {g.get("facetParameter") or f.get("facetParameter"): [v.get("id")]}
        if facets:
            d = page("", 0, facets)
            total = d.get("total", 0)
    posts = list(d.get("jobPostings", []))
    if total <= 100:
        for offset in range(20, total, 20):
            posts += page("", offset, facets).get("jobPostings", [])
    else:
        for term in WD_TERMS:
            for offset in (0, 20):
                r = page(term, offset, facets)
                got = r.get("jobPostings", [])
                posts += got
                if len(got) < 20 or not any(candidate(p.get("title")) for p in got):
                    break
    seen = set()
    for p in posts:
        path = p.get("externalPath", "")
        if not path or path in seen or not candidate(p.get("title")):
            continue
        seen.add(path)
        sid = f"wd-{tenant}-{path.rsplit('_', 1)[-1]}"
        prev = PREV_ROLES.get(hashlib.md5(sid.encode()).hexdigest()[:10])
        if prev:
            yield dict(source="workday", source_id=sid, employer=employer, title=p.get("title", ""), url=prev["url"],
                       location=prev.get("location", ""), description="", posted=prev.get("posted", ""),
                       employment_type="", workplace="", salary_text="", remote_flag=None, _reuse=prev)
            continue
        time.sleep(1.2)
        try:
            info = json.loads(get(base + path, headers={"Accept": "application/json", "User-Agent": BOT_UA}, tries=2)).get("jobPostingInfo", {})
        except Exception:
            info = {}
        locs = [info.get("location", "")] + (info.get("additionalLocations") or [])
        yield dict(
            source="workday", source_id=sid, employer=employer,
            title=p.get("title", ""), url=info.get("externalUrl") or f"https://{host}/en-US/{site}{path}",
            location="; ".join(l for l in locs if l) or p.get("locationsText", ""),
            description=strip_html(info.get("jobDescription", "")), posted=(info.get("startDate") or "")[:10],
            employment_type=info.get("timeType", ""), workplace="", salary_text="", remote_flag=None,
        )

# ---------------- SAP SuccessFactors career sites (RSS search) ----------------
def split_title_location(title):
    """'CX Strategy (Mumbai (ex Bombay), IN)' -> ('CX Strategy', 'Mumbai (ex Bombay), IN'). Brackets inside the place are kept."""
    t = title.rstrip()
    if not t.endswith(")"):
        return title.strip(), ""
    depth = 0
    for i in range(len(t) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(t[i], 0)
        if depth == 0:
            return (t[:i].strip(), t[i + 1:-1].strip()) if t[:i].strip() else (title.strip(), "")
    return title.strip(), ""


def sf_country(loc):
    """The two-letter country SuccessFactors puts at the end of a place ("Perth, WA, AU, 6000" -> "AU"), or "" if none.
    WA, SA and NT are Australian states, not countries."""
    m = re.search(r",\s*([A-Z]{2})\s*(?:,\s*[\w -]+)?$", loc or "")
    return "" if not m or m.group(1) in ("WA", "SA", "NT") else m.group(1)


def sf_rss(host, employer, locale="en_US"):
    seen = set()
    for kw in KEYWORDS:
        url = f"https://{host}/services/rss/job/?" + urllib.parse.urlencode({"locale": locale, "keywords": kw})
        root = ET.fromstring(get(url))
        for it in root.iter("item"):
            link = it.findtext("link") or ""
            title = (it.findtext("title") or "").strip()
            if link in seen or not candidate(title):
                continue
            seen.add(link)
            title, loc = split_title_location(title)
            if sf_country(loc) not in ("", "AU"):
                continue   # SuccessFactors names the country, e.g. "Mumbai (ex Bombay), IN": not an Australian role
            pub = it.findtext("pubDate") or ""
            try:
                posted = time.strftime("%Y-%m-%d", time.strptime(pub[:16], "%a, %d %b %Y"))
            except Exception:
                posted = ""
            yield dict(
                source="successfactors", source_id="sf-" + host + "-" + link.split("?")[0].rstrip("/").rsplit("/", 1)[-1],
                employer=employer, title=title, url=link, location=loc,
                description=strip_html(it.findtext("description") or ""), posted=posted,
                employment_type="", workplace="", salary_text="", remote_flag=None,
            )
        time.sleep(DELAY)


# ---------------- Radancy / TalentBrew career sites (e.g. Bupa) ----------------
def radancy(host, employer):
    seen = set()
    for kw in KEYWORDS:
        h = get(f"https://{host}/search-jobs/{urllib.parse.quote(kw)}").decode("utf8", "ignore")
        for path, inner in re.findall(r'href="(/job/[^"]+)"[^>]*>(.*?)</a>', h, re.S):
            t = re.search(r"<h2[^>]*>(.*?)</h2>", inner, re.S)
            title = strip_html(t.group(1) if t else inner).split("\n")[0].strip()
            if path in seen or not candidate(title):
                continue
            seen.add(path)
            time.sleep(DELAY)
            try:
                d = get(f"https://{host}{path}").decode("utf8", "ignore")
            except Exception:
                continue
            ld = jsonld_job(d) or {}
            title = (ld.get("title") or title).split("\n")[0].strip()
            yield dict(
                source="radancy", source_id="rd-" + path.rsplit("/", 1)[-1], employer=employer,
                title=title, url=f"https://{host}{path}",
                location=ld.get("location") or path.split("/")[2].replace("-", " ").title(),
                description=ld.get("description", ""), posted=ld.get("posted", ""),
                employment_type=ld.get("employment_type", ""), workplace=ld.get("workplace", ""),
                salary_text=ld.get("salary_text", ""), remote_flag=None,
            )
        time.sleep(DELAY)


# ---------------- Victorian Government (careers.vic.gov.au) ----------------
def vic_gov():
    seen = set()
    for kw in KEYWORDS:
        h = get("https://www.careers.vic.gov.au/jobs?" + urllib.parse.urlencode({"keywords": kw})).decode("utf8", "ignore")
        for row in h.split('class="views-row"')[1:]:
            m = re.search(r'href="(/job/[^"]+)"><h3>(.*?)</h3>', row, re.S)
            if not m:
                continue
            path, title = m.group(1), strip_html(m.group(2))
            if path in seen or not candidate(title):
                continue
            seen.add(path)
            dept = re.search(r"</h3></a>\s*<p[^>]*>(.*?)</p>", row, re.S)
            def field(label):
                mm = re.search(r"<strong>%s:</strong></p>\s*<p>(.*?)</p>" % label, row, re.S)
                return strip_html(mm.group(1)) if mm else ""
            closes = ""
            try:
                closes = datetime.datetime.strptime(re.sub(r"^\w+day\s+", "", field("Applications close")), "%d %B %Y").date().isoformat()
            except Exception:
                pass
            blurb = re.search(r"Applications close:.*?</p>\s*</div>.*?<p>(.*?)</p>", row, re.S)
            desc = strip_html(blurb.group(1)) if blurb else ""
            time.sleep(DELAY)
            try:
                d = get("https://www.careers.vic.gov.au" + path).decode("utf8", "ignore")
                # The ad itself sits in the "description" field (the page has no <main> element)
                main = re.search(r'field--name-description[^>]*>(.*?)</div>\s*(?:</div>|<div)', d, re.S) or re.search(r"<main[^>]*>(.*?)</main>", d, re.S)
                if main:
                    desc = strip_html(main.group(1))[:12000]
            except Exception:
                pass
            yield dict(
                source="vic-gov", source_id="vic-" + path.rsplit("-", 1)[-1], closes=closes,
                employer=strip_html(dept.group(1)) if dept else "Victorian Government",
                title=title, url="https://www.careers.vic.gov.au" + path,
                location=(field("Location") + ", VIC").strip(", "), description=desc, posted="",
                employment_type=field("Work Type"), workplace="", salary_text=field("Salary"), remote_flag=None,
            )
        time.sleep(DELAY)


# ---------------- Victorian Government "jobtools" boards (jobs.careers.vic.gov.au) ----------------
# Some departments (e.g. DFFH) run their own board on this system. Unlike careers.vic.gov.au it lets GitHub in.
def vic_jobtools(organid, employer):
    base = "https://jobs.careers.vic.gov.au/jobtools/"
    page = get(f"{base}jncustomsearch.searchResults?in_organid={organid}&in_jobDate=All").decode("utf8", "ignore")
    total = int((re.search(r"Displaying \d+ - \d+ of (\d+)", page) or [0, 0])[1])
    offset, seen = 0, set()
    while True:
        for li in page.split('class="job-item"')[1:]:
            m = re.search(r'viewFullSingle\?in_organid=\d+&amp;in_jnCounter=(\d+)"[^>]*>\s*(.*?)\s*</a>', li, re.S)
            if not m or m.group(1) in seen:
                continue
            jn, title = m.group(1), strip_html(m.group(2))
            seen.add(jn)
            if not candidate(title):
                continue
            def field(label):
                mm = re.search(r'%s</span>\s*(.*?)\s*</p>' % re.escape(label), li, re.S)
                return strip_html(mm.group(1)) if mm else ""
            loc = re.search(r'Location:</span>\s*(.*?)\s*</p>', li, re.S)
            closes = ""
            try:
                closes = datetime.datetime.strptime(field("Closing date: "), "%d-%b-%Y").date().isoformat()
            except Exception:
                pass
            url = f"{base}jncustomsearch.viewFullSingle?in_organid={organid}&in_jnCounter={jn}"
            desc = ""
            time.sleep(DELAY)
            try:
                d = re.sub(r"<script.*?</script>|<style.*?</style>", " ", get(url).decode("utf8", "ignore"), flags=re.S)
                i = d.find(title[:40])
                desc = strip_html(d[i if i > 0 else 0:])[:12000]
            except Exception:
                pass
            yield dict(source="vic-jobtools", source_id=f"vjt-{jn}", closes=closes, employer=employer, title=title, url=url,
                       location=((strip_html(loc.group(1)) if loc else "") + ", VIC").strip(", "), description=desc, posted="",
                       employment_type=field("Work type: "), workplace="", salary_text="", remote_flag=None)
        offset += 20
        if offset >= total or offset > 400:
            break
        # The next page is a form post, carrying the page's hidden fields
        form = dict(re.findall(r'<INPUT TYPE="hidden" NAME="([^"]+)" VALUE="([^"]*)"', page, re.I))
        form.update({"in_organid": str(organid), "in_pg": str(offset), "in_nav": "next_set", "in_jobDate": "All"})
        time.sleep(DELAY)
        page = get(base + "jncustomsearch.searchAction", data=urllib.parse.urlencode(form).encode()).decode("utf8", "ignore")


# ---------------- BambooHR career pages ----------------
def bamboohr(company, employer):
    d = get_json(f"https://{company}.bamboohr.com/careers/list")
    for j in d.get("result", []):
        title = (j.get("jobOpeningName") or "").strip()
        if not candidate(title):
            continue
        loc = j.get("location") or {}
        desc = ""
        try:
            det = get_json(f"https://{company}.bamboohr.com/careers/{j['id']}/detail")
            desc = strip_html(((det.get("result") or {}).get("jobOpening") or {}).get("description", ""))[:12000]
        except Exception:
            pass
        yield dict(source="bamboohr", source_id=f"bamboo-{company}-{j['id']}", employer=employer, title=title,
                   url=f"https://{company}.bamboohr.com/careers/{j['id']}",
                   location=", ".join(x for x in (loc.get("city"), loc.get("state")) if x), description=desc, posted="",
                   employment_type=j.get("employmentStatusLabel") or "", workplace="Remote" if j.get("isRemote") else "",
                   salary_text="", remote_flag=bool(j.get("isRemote")) or None)



# ---------------- South Australian Government (iworkfor.sa.gov.au) ----------------
def _session():
    import http.cookiejar
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def go(url, data=None, headers=None):
        h = dict(UA); h.update(headers or {})
        return op.open(urllib.request.Request(url, data=data, headers=h), timeout=40).read().decode("utf8", "ignore")
    return go


def sa_gov():
    base = "https://www.iworkfor.sa.gov.au"
    go, seen = _session(), set()
    for kw in KEYWORDS:
        home = go(base + "/")
        form = re.search(r'<FORM name="mainForm".*?</FORM>', home, re.S | re.I)
        if not form:
            raise RuntimeError("SA search form not found")
        fields = []
        for m in re.finditer(r"<INPUT([^>]*)>", form.group(0), re.I):
            a = m.group(1)
            n, v, t = (re.search(p, a) for p in (r'name="([^"]+)"', r"""value=['"]([^'"]*)['"]""", r'type="([^"]+)"'))
            if n and not (t and t.group(1).lower() in ("checkbox", "button", "reset")):
                fields.append((n.group(1), v.group(1) if v else ""))
        fields = [(k, kw if k == "Advert[Data]" else "Search" if k == "action" else v) for k, v in fields]
        time.sleep(DELAY)
        res = go(base + "/page.php?pageID=842&windowUID=0", urllib.parse.urlencode(fields).encode(),
                 {"Content-Type": "application/x-www-form-urlencoded", "Referer": base + "/"})
        res = res[res.find('id="report"'):]
        for link, title in re.findall(r'<a[^>]+href="((?:https://www\.iworkfor\.sa\.gov\.au)?/jb/page/[^"]+)"[^>]*>\s*([^<]{3,150}?)\s*</a>', res):
            title = html.unescape(title).strip()
            url = urllib.parse.urljoin(base, html.unescape(link))
            if url in seen or not candidate(title):
                continue
            seen.add(url)
            time.sleep(DELAY)
            try:
                d = re.sub(r"<script.*?</script>|<style.*?</style>", " ", go(url), flags=re.S)
            except Exception:
                d = ""
            body = d[d.find(">", d.find('class="aBody"')) + 1:] if 'class="aBody"' in d else d
            text = strip_html(body)
            def field(label):
                m = re.search(r"<b>\s*%s:?\s*</b>\s*(.*?)<br" % label, body, re.S | re.I)
                return strip_html(m.group(1)).strip() if m else ""
            agency = re.search(r'^\s*<div class="aText">\s*(?:<!--.*?-->\s*)*<b>\s*([^<:]{3,120}?)\s*</b>', body, re.S)
            m = re.search(r"Salary Range:\s*([^\n]{3,80}?)(?:\s{2,}|Location:|$)", text)
            salary = m.group(1).strip() if m else ""
            closes = ""
            ref = field("Job reference")
            loc = re.sub(r"^\d{4}\s*-\s*", "", field("Location")).title() or "Adelaide"
            yield dict(source="sa-gov", source_id="sa-" + (ref or url.rstrip("/").rsplit("/", 1)[-1][-40:]), closes=closes,
                       employer=(html.unescape(agency.group(1)).strip() if agency else "South Australian Government"), title=title, url=url,
                       location=loc + ", SA", description=text[:12000],
                       posted="", employment_type=field("Job status"), workplace="", salary_text=salary, remote_flag=None)


# ---------------- Northern Territory Government (jobs.nt.gov.au) ----------------
def nt_gov():
    go, seen = _session(), set()
    go("https://jobs.nt.gov.au/Home/Search")
    for kw in KEYWORDS:
        time.sleep(DELAY)
        d = json.loads(go("https://jobs.nt.gov.au/Home/Search", json.dumps({"Keyword": kw}).encode(),
                          {"Content-Type": "application/json; charset=utf-8"}))
        for j in d.get("data") or []:
            title = (j.get("jobTitle") or "").strip()
            rid = j.get("rtfId")
            if rid in seen or not candidate(title) or j.get("isCanceled"):
                continue
            seen.add(rid)
            closes = ""
            m = re.search(r"/Date\((\d+)\)/", str(j.get("closingDateAsDateTime") or j.get("closingDate") or ""))
            if m:
                closes = datetime.datetime.utcfromtimestamp(int(m.group(1)) / 1000).date().isoformat()
            posted = ""
            m = re.search(r"/Date\((\d+)\)/", str(j.get("dateAdded") or ""))
            if m:
                posted = datetime.datetime.utcfromtimestamp(int(m.group(1)) / 1000).date().isoformat()
            yield dict(source="nt-gov", source_id=f"nt-{rid}", closes=closes,
                       employer=j.get("agency") or "Northern Territory Government", title=title,
                       url=f"https://jobs.nt.gov.au/Home/JobDetails?rtfId={rid}",
                       location=((j.get("locations") or "Darwin").strip() + ", NT"),
                       description=strip_html(j.get("primaryObjective") or "")[:12000], posted=posted,
                       employment_type=j.get("vacancyType") or "", workplace="",
                       salary_text=(j.get("getFormattedDesignationList") or "")[:200], remote_flag=None)


# ---------------- Teamtailor career sites (an RSS feed of every open job) ----------------
def _rss_date(s):
    """RSS dates like "Wed, 09 Dec 2026 11:10:07 +1100" -> "2026-12-09" (the board expects YYYY-MM-DD)."""
    try:
        return email.utils.parsedate_to_datetime(s).strftime("%Y-%m-%d")
    except Exception:
        return (s or "")[:10]


def teamtailor(host, employer):
    x = get(f"https://{host}/jobs.rss").decode("utf8", "ignore")
    for item in re.findall(r"<item>(.*?)</item>", x, re.S):
        def tag(t):
            m = re.search(r"<%s>(.*?)</%s>" % (t, t), item, re.S)
            return html.unescape(re.sub(r"^<!\[CDATA\[|\]\]>$", "", m.group(1).strip())) if m else ""
        title = tag("title")
        if not candidate(title):
            continue
        city = ", ".join(c for c in re.findall(r"<tt:city>(.*?)</tt:city>", item) if c) or tag("tt:city")
        yield dict(source="teamtailor", source_id="tt-" + tag("guid")[-60:], employer=employer, title=title, url=tag("link"),
                   location=city, description=strip_html(tag("description"))[:12000], posted=_rss_date(tag("pubDate")),
                   employment_type="", workplace=tag("remoteStatus"), salary_text="", remote_flag=None)


# ---------------- Oracle Taleo career sections ----------------
def taleo(host, section, portal, employer):
    url = f"https://{host}/careersection/rest/jobboard/searchjobs?lang=en&portal={portal}"
    body = {"multilineEnabled": False, "sortingSelection": {"sortBySelectionParam": "3", "ascendingSortingOrder": "false"},
            "fieldData": {"fields": {"KEYWORD": "", "LOCATION": ""}, "valid": True}, "filterSelectionParam": {"searchFilterSelections": []},
            "advancedSearchFiltersSelectionParam": {"searchFilterSelections": []}, "pageNo": 1}
    seen, ids = 0, set()
    while True:
        d = json.loads(get(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "tz": "GMT+08:00",
                                                                        "tzname": "Australia/Perth"}))
        reqs = d.get("requisitionList") or []
        for r in reqs:
            cols = r.get("column") or []
            title = (cols[0] if cols else "").strip()
            if not candidate(title):
                continue
            jid = r.get("contestNo") or r.get("jobId")
            if jid in ids:
                continue
            ids.add(jid)
            loc = cols[1] if len(cols) > 1 else ""
            loc = ", ".join(json.loads(loc)) if loc.startswith("[") else loc
            yield dict(source="taleo", source_id=f"taleo-{host.split('.')[0]}-{jid}", employer=employer, title=title,
                       url=f"https://{host}/careersection/{section}/jobdetail.ftl?job={jid}&lang=en", location=loc, description="",
                       posted=cols[2] if len(cols) > 2 else "", employment_type="", workplace="", salary_text="", remote_flag=None)
        seen += len(reqs)
        total = (d.get("pagingData") or {}).get("totalCount", 0)
        if not reqs or seen >= total or body["pageNo"] >= 30:
            break
        body["pageNo"] += 1
        time.sleep(DELAY)



# ---------------- Atlassian's own careers feed ----------------
def atlassian():
    for j in get_json("https://www.atlassian.com/endpoint/careers/listings"):
        title = (j.get("title") or "").strip()
        locs = j.get("locations") or []
        if isinstance(locs, str):
            locs = [locs]
        au = [l for l in locs if "Australia" in l]
        if not au or not candidate(title):
            continue
        desc = " ".join(strip_html(j.get(k) or "") for k in ("overview", "responsibilities", "qualifications"))
        yield dict(source="atlassian", source_id=f"atlassian-{j.get('id')}", employer="Atlassian", title=title,
                   url=f"https://www.atlassian.com/company/careers/details/{j.get('id')}", apply_url=j.get("applyUrl", ""),
                   location="; ".join(au), description=desc[:12000], posted="", employment_type=j.get("type", ""),
                   workplace="", salary_text="", remote_flag=None)


# ---------------- Workable job boards ----------------
def workable(account, employer):
    d = get_json(f"https://apply.workable.com/api/v1/widget/accounts/{account}")
    for j in d.get("jobs", []):
        title = (j.get("title") or "").strip()
        if not candidate(title):
            continue
        loc = ", ".join(x for x in (j.get("city"), j.get("state"), j.get("country")) if x)
        yield dict(source="workable", source_id=f"wk-{account}-{j.get('shortcode')}", employer=employer, title=title,
                   url=j.get("url") or j.get("shortlink"), location=loc, description="", posted=j.get("published_on", ""),
                   employment_type=j.get("employment_type", ""), workplace="Remote" if str(j.get("telecommuting")) == "True" else "",
                   salary_text="", remote_flag=None)

VIC_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vic_cache.json")


def vic_gov_or_cache():
    """careers.vic.gov.au blocks GitHub's computers (Cloudflare returns 403 to their whole network), so when the live
    scrape fails, use the saved copy in vic_cache.json, skipping any role whose closing date has passed.
    Refresh the saved copy from a computer the site does let in: python vic_refresh.py"""
    try:
        return list(vic_gov())
    except Exception as e:
        today = (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).date().isoformat()
        cached = json.load(open(VIC_CACHE)) if os.path.exists(VIC_CACHE) else {"jobs": []}
        live = [j for j in cached["jobs"] if not j.get("closes") or j["closes"] >= today]
        print(f"note vic-gov: live site unavailable ({e}); using saved copy from {cached.get('saved', '?')}: {len(live)} open roles")
        return live


# ---------------- Avature career sites (e.g. Woolworths Group) ----------------
def avature(base, employer):
    """base like https://careers.woolworthsgroup.com.au/en_GB/apply"""
    seen = set()
    for kw in KEYWORDS:
        raw = b""
        for path in ("search-jobs/feed/", "SearchJobs/feed/"):
            try:
                raw = get(f"{base}/{path}?" + urllib.parse.urlencode({"jobRecordsPerPage": 100, "search": kw}))
                if b"<item>" in raw:
                    break
            except Exception:
                continue
        if b"<rss" not in raw:
            continue
        root = ET.fromstring(raw)
        for it in root.iter("item"):
            link = (it.findtext("link") or "").strip()
            title = (it.findtext("title") or "").strip()
            if link in seen or not candidate(title):
                continue
            seen.add(link)
            time.sleep(DELAY)
            try:
                d = get(link).decode("utf8", "ignore")
            except Exception:
                continue
            ld = jsonld_job(d) or {}
            def field(label):
                m = re.search(label + r"\s*</[^>]+>\s*(?:<[^>]+>\s*)*([^<]+)", d)
                return html.unescape(m.group(1)).strip() if m else ""
            brand = field("Brand")
            loc = ld.get("location") or field("Location").rstrip(", ")
            if not loc:  # newer Avature layout: label and value in separate field divs
                m = (re.search(r"field--location.*?field__value[^>]*>\s*([^<]+)", d, re.S)
                     or re.search(r"field__label[^>]*>\s*(?:Location|City|Work location)s?\s*<.*?field__value[^>]*>\s*([^<]+)", d, re.S | re.I))
                loc = html.unescape(m.group(1)).strip() if m else ""
            yield dict(
                source="avature", source_id="av-" + link.rstrip("/").rsplit("/", 1)[-1],
                employer=f"{employer} ({brand})" if brand and brand.lower() not in employer.lower() else employer,
                title=ld.get("title") or title, url=link,
                location=loc,
                description=ld.get("description", ""), posted=ld.get("posted", ""),
                employment_type=ld.get("employment_type") or field("Employment type"), workplace="",
                salary_text=ld.get("salary_text", ""), remote_flag=None,
            )
        time.sleep(DELAY)


# ---------------- Link resolution ----------------
TRACKING = re.compile(r"[?&](utm_[a-z]+|feedId|source)=[^&]*", re.I)


def clean_url(u):
    u = TRACKING.sub("", u or "")
    return u.replace("/?&", "/?").rstrip("?&")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def final_url(u, hops=5):
    """Follow redirects by hand so we can see where a job link really lands."""
    op = urllib.request.build_opener(_NoRedirect)
    for _ in range(hops):
        try:
            r = op.open(urllib.request.Request(u, headers=UA), timeout=15)
            return u, r.status
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location")
            if e.code in (301, 302, 303, 307, 308) and loc:
                u = urllib.parse.urljoin(u, loc)
                continue
            return u, e.code
        except Exception:
            return u, None  # host not reachable from here: can't verify
    return u, None


def resolve_link(job):
    """Return (url, link_type). link_type: 'ad' (the job's own page), 'apply' (its application form),
    'search' (employer's job search for this title), or 'unverified'."""
    if job["url"].startswith("https://www.apsjobs.gov.au/s/job-search?"):
        return job["url"], "search"   # an APS Jobs search for this title (the Gazette gave no link to the ad)
    url = clean_url(job["url"])
    end, status = final_url(url)
    path = urllib.parse.urlparse(end).path.strip("/")
    landed_on_home = path in ("", "en", "en-us", "jobs", "careers", "home", "home-page", "jobs/search") or len(path) < 4
    if status is None and not landed_on_home:
        return url, "unverified"
    if status == 200 and not landed_on_home:
        return end if urllib.parse.urlparse(end).netloc == urllib.parse.urlparse(url).netloc else url, "ad"
    host = urllib.parse.urlparse(end).netloc
    found = find_on_careers_site(host, job["title"]) if host else None
    if found:
        return found, "ad"
    if job.get("apply_url"):
        return job["apply_url"], "search" if "apsjobs.gov.au/s/job-search?" in job["apply_url"] else "apply"
    host = urllib.parse.urlparse(end).netloc
    return f"https://{host}/jobs/search?" + urllib.parse.urlencode({"keywords": job["title"]}), "search"


def _norm(t):
    return re.sub(r"[^a-z0-9]+", " ", html.unescape(t or "").lower()).strip()


def find_on_careers_site(host, title):
    """PageUp employers that moved to their own 'Careers Site' (same platform as WA Gov):
    search the site for the title and return the matching job's own page."""
    try:
        h = get(f"https://{host}/jobs/search?" + urllib.parse.urlencode({"query": title}), tries=1, timeout=15).decode("utf8", "ignore")
    except Exception:
        return None
    want = _norm(title)
    cards = re.findall(r'href="(https://%s/jobs/(?!search)[^"]+)"[^>]*>([^<]+)</a>' % re.escape(host), h)
    for link, text in cards:
        if _norm(text) == want:
            return link
    loose = {link for link, text in cards if _norm(text).startswith(want) or want.startswith(_norm(text))}
    return loose.pop() if len(loose) == 1 else None


# ---------------- Queensland Government (smartjobs.qld.gov.au) ----------------
QLD = "https://smartjobs.qld.gov.au/jobtools/"


def qld_gov():
    seen = set()
    for kw in KEYWORDS:
        data = urllib.parse.urlencode({"in_organid": "14904", "in_skills": kw, "in_jobDate": "All", "in_sessionid": "",
                                       "in_version": "", "in_exact_phrase_match": "Y"}).encode()
        h = get(QLD + "jncustomsearch.searchResults", data=data).decode("utf8", "ignore")
        for li in h.split('<!--Summary Body')[1:]:
            m = re.search(r'HREF="(jncustomsearch\.viewFullSingle\?[^"]*in_jnCounter=(\d+)[^"]*)".*?<strong>(.*?)</strong>,?\s*([^<]*)</span>', li, re.S)
            if not m:
                continue
            counter, title, agency = m.group(2), strip_html(m.group(3)), strip_html(m.group(4))
            if counter in seen or not candidate(title):
                continue
            seen.add(counter)
            etype = re.search(r'<span class="type">(.*?)</span>', li, re.S)
            loc = re.search(r'class="locality">(.*?)</strong>', li, re.S)
            snippet = re.search(r'class="search-description">(.*?)</div>', li, re.S)
            url = f"{QLD}jncustomsearch.viewFullSingle?in_organid=14904&in_jnCounter={counter}"
            desc, sal = strip_html(snippet.group(1)) if snippet else "", ""
            time.sleep(DELAY)
            try:
                d = get(url).decode("utf8", "ignore")
                body = re.search(r'<div id="content">(.*?)<!-- End Content', d, re.S)
                desc = strip_html(body.group(1))[:12000] if body else desc
                s = re.search(r"Salary[^$]{0,80}(\$[\d,]+[^<]{0,60})", d)
                sal = strip_html(s.group(1)) if s else ""
            except Exception:
                pass
            yield dict(
                source="qld-gov", source_id="qld-" + counter, employer=agency or "Queensland Government",
                title=title, url=url, location=(strip_html(loc.group(1)) + ", QLD") if loc else "QLD",
                description=desc, posted="", employment_type=strip_html(etype.group(1)) if etype else "",
                workplace="", salary_text=sal, remote_flag=None,
            )
        time.sleep(DELAY)


# ---------------- Australian Public Service Gazette (APS Jobs vacancies, CC BY 4.0) ----------------
# Daily PDF published by the APS Commission. Licence: CC BY 4.0, EXCEPT contact persons' names,
# phone numbers and emails, which must not be reproduced, so we strip them.
import datetime, subprocess, tempfile, os

GAZETTE = "https://s3-ap-southeast-2.amazonaws.com/apsc.gazette/"
PERSONAL = re.compile(r"(?im)^.*(contact\s*(name|officer|person)|position contact|phone|telephone|mobile|e-?mail).*$|"
                      r"[\w.+-]+@[\w-]+\.[\w.]+|(?:\+?61|0)[2-478](?:[ -]?\d){8}")


def _gazette_pdf(day):
    """Fetch one day's Daily Gazette PDF. The issue number is the ISO week minus one; try neighbours too."""
    wk = day.isocalendar()[1]
    label = day.strftime("%A - ") + f"{day.day:02d} " + day.strftime("%B %Y")
    for n in (wk - 1, wk, wk - 2):
        name = f"PS{n} Daily Gazette {label}.pdf"
        try:
            return name, get(GAZETTE + urllib.parse.quote(name), tries=1)
        except Exception:
            continue
    return None, None


def _pdf_text(blob):
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(blob)
        path = f.name
    try:
        return subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, timeout=120).stdout
    finally:
        os.unlink(path)


LABELS = ["Job Title", "Job Type", "Location", "Salary", "Future Merit\nLocations", "Office\nArrangement\nDetails",
          "Office\nArrangement", "Classification", "Position Number", "Agency Website", "Job Description"]


def aps_gazette(days=21):
    today = datetime.date.today()
    seen = set()
    for back in range(days):
        day = today - datetime.timedelta(days=back)
        if day.weekday() >= 5:
            continue
        name, blob = _gazette_pdf(day)
        if not blob:
            continue
        for v in parse_gazette(_pdf_text(blob)):
            if v["vn"] in seen or not v["title"] or not candidate(v["title"]):
                continue
            try:
                if datetime.datetime.strptime(v["closing"].split(" ", 1)[1], "%d %B %Y").date() < today:
                    continue
            except Exception:
                pass
            seen.add(v["vn"])
            f = v["fields"]
            url = f["Job Description"] if f["Job Description"].startswith("http") else f["Agency Website"]
            # No link to the ad itself: an APS Jobs search for the title lands on the role (APS Jobs reads searchString).
            search = "https://www.apsjobs.gov.au/s/job-search?" + urllib.parse.urlencode({"searchString": v["title"]}, quote_via=urllib.parse.quote)
            yield dict(
                source="aps-gazette", source_id="aps-" + v["vn"], employer=v["agency"], title=v["title"],
                url=url or search, location=f["Location"],
                description=v["description"], posted=day.isoformat(),
                employment_type=f["Job Type"], workplace=f["Office\nArrangement"], salary_text=f["Salary"],
                remote_flag=None, apply_url=search,
            )
        time.sleep(DELAY)


def parse_gazette(text):
    """Split a Daily Gazette's text into vacancies."""
    text = text.replace("\x0c", "\n")
    text = re.sub(r"(?m)^(Australian Public Service Gazette|PS\d+ Daily Gazette .*\.pdf|Page \d+ of \d+)[ \t]*$\n?", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    parts = re.split(r"\nVacancy (VN-\d+)\n", text)
    for k in range(1, len(parts) - 1, 2):
        vn, block, before = parts[k], parts[k + 1], parts[k - 1]
        # The closing date sits before or after the agency name, depending on page layout.
        header = block.split("\nJob Title\n", 1)[0]
        cm = re.search(r"Closing Date:([^\n]*)", header)
        head = re.sub(r"Closing Date:[^\n]*", "", header).strip().split("\n\n")[0]
        lines = [l.strip() for l in head.split("\n") if l.strip()]
        if not lines:
            # Other layout: "Portfolio / Agency / Division" sits just above the "Vacancy VN-" line.
            prev = [l.strip() for l in before.rstrip().rsplit("\n\n", 1)[-1].split("\n") if l.strip()]
            lines = prev
        AGENCY_WORDS = re.compile(r"Department|Agency|Authority|Commission|Office|Service|Bureau|Australian|National|Tribunal|"
                                  r"Court|Limited|Council|Institute|Museum|Gallery|Library|Archives|Centre|Board|Organisation|Corporation|Regulator")
        named = [i for i, l in enumerate(lines) if AGENCY_WORDS.search(l)]
        lines = lines[named[0]:] if named else lines
        agency = lines[0] if lines else ""
        if len(lines) > 1 and (len(agency) > 38 or lines[1][:1].islower() or agency.endswith((" and", " of", " for", " the"))):
            agency += " " + lines[1]  # the name wrapped onto a second line
        f = {}
        for lab in LABELS:
            m = re.search(r"\n%s\n\n(.*?)\n\n" % re.escape(lab), block, re.S)
            f[lab] = " ".join(m.group(1).split()) if m else ""
        m = re.search(r"\nJob Description\n\n\S+\n\n(.*)", block, re.S)
        desc = PERSONAL.sub("", m.group(1) if m else "")
        yield dict(vn=vn, agency=agency, closing=cm.group(1).strip() if cm else "", title=f["Job Title"],
                   fields=f, description=strip_html(desc)[:12000])


# ---------------- Oracle Recruiting Cloud (public candidate-experience API) ----------------
def oracle(host, site, employer):
    seen = set()
    base = f"https://{host}/hcmRestApi/resources/latest/"
    for kw in KEYWORDS:
        finder = f'findReqs;siteNumber={site},limit=50,keyword="{kw}",sortBy=POSTING_DATES_DESC'
        url = base + "recruitingCEJobRequisitions?onlyData=true&expand=requisitionList.secondaryLocations&finder=" + urllib.parse.quote(finder, safe=";=,")
        d = get_json(url, headers={"Accept": "application/json"})
        for it in d.get("items", []):
            for r in it.get("requisitionList", []):
                rid = str(r.get("Id"))
                if rid in seen or not candidate(r.get("Title")):
                    continue
                seen.add(rid)
                time.sleep(DELAY)
                desc = r.get("ShortDescriptionStr") or ""
                try:
                    det = get_json(base + "recruitingCEJobRequisitionDetails?expand=all&onlyData=true&finder=" +
                                   urllib.parse.quote(f'ById;Id="{rid}",siteNumber={site}', safe=";=,"), headers={"Accept": "application/json"})
                    di = (det.get("items") or [{}])[0]
                    desc = " ".join(strip_html(di.get(k) or "") for k in ("ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr"))
                except Exception:
                    di = {}
                locs = [r.get("PrimaryLocation", "")] + [l.get("Name", "") for l in (r.get("secondaryLocations") or [])]
                yield dict(
                    source="oracle", source_id=f"or-{host.split('.')[0]}-{rid}", employer=employer,
                    title=r.get("Title", ""), url=f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{rid}",
                    location="; ".join(l for l in locs if l), description=desc, posted=(r.get("PostedDate") or "")[:10],
                    employment_type=di.get("JobSchedule", "") or r.get("JobSchedule", "") or "",
                    workplace=r.get("WorkplaceType", "") or "", salary_text="", remote_flag=None,
                )
        time.sleep(DELAY)


# ---------------- Eightfold career sites ----------------
def eightfold(host, domain, employer):
    seen = set()
    for kw in KEYWORDS:
        d = get_json(f"https://{host}/api/apply/v2/jobs?" + urllib.parse.urlencode({"domain": domain, "query": kw, "num": 50, "location": "Australia"}))
        for p in d.get("positions", []):
            pid = str(p.get("id"))
            if pid in seen or not candidate(p.get("name")):
                continue
            seen.add(pid)
            time.sleep(DELAY)
            try:
                det = get_json(f"https://{host}/api/apply/v2/jobs/{pid}?" + urllib.parse.urlencode({"domain": domain}))
            except Exception:
                det = {}
            yield dict(
                source="eightfold", source_id=f"ef-{domain}-{pid}", employer=employer, title=p.get("name", ""),
                url=p.get("canonicalPositionUrl") or f"https://{host}/careers/job/{pid}",
                location="; ".join(p.get("locations") or [p.get("location", "")]),
                description=strip_html(det.get("job_description", "")),
                posted=time.strftime("%Y-%m-%d", time.gmtime(p.get("t_create") or 0)) if p.get("t_create") else "",
                employment_type=p.get("type", "") or "", workplace=p.get("work_location_option", "") or "", salary_text="", remote_flag=None,
            )
        time.sleep(DELAY)


# ---------------- Phenom career sites (e.g. IAG, QBE, PwC) ----------------
def phenom(home, employer):
    """home: the site's home page, e.g. https://careers.iag.com.au/global/en"""
    u = urllib.parse.urlparse(home)
    host, parts = u.netloc, [p for p in u.path.split("/") if p]
    country, lang = (parts + ["global", "en"])[:2]
    page = get(home).decode("utf8", "ignore")
    ref = re.search(r'"refNum"\s*:\s*"([^"]+)"', page)
    seen = set()
    for kw in KEYWORDS:
        body = {"lang": f"{lang}_{country}", "deviceType": "desktop", "country": country, "pageName": "search-results",
                "ddoKey": "refineSearch", "sortBy": "", "subsearch": "", "from": 0, "jobs": True, "counts": True,
                "all_fields": ["category", "country", "state", "city", "type"], "size": 50, "clearAll": False,
                "jdsource": "facets", "isSliderEnable": False, "pageId": "page20", "siteType": "external",
                "keywords": kw, "global": True, "selected_fields": {}, "locationData": {}}
        if ref:
            body["refNum"] = ref.group(1)
        d = json.loads(get(f"https://{host}/widgets", data=json.dumps(body).encode(),
                           headers={"Content-Type": "application/json", "Accept": "application/json"}))
        for j in ((d.get("refineSearch") or {}).get("data") or {}).get("jobs", []):
            jid = str(j.get("jobSeqNo") or j.get("jobId"))
            if jid in seen or not candidate(j.get("title")):
                continue
            seen.add(jid)
            loc = j.get("location") or ", ".join(x for x in [j.get("city"), j.get("state"), j.get("country")] if x)
            yield dict(
                source="phenom", source_id=f"ph-{host}-{jid}", employer=employer, title=j.get("title", ""),
                url=f"https://{host}/{country}/{lang}/job/{j.get('jobId') or jid}",
                location=loc, description=strip_html(j.get("descriptionTeaser", "")),
                posted=(j.get("postedDate") or "")[:10], employment_type=j.get("type", "") or "",
                workplace=j.get("remote", "") if isinstance(j.get("remote"), str) else "", salary_text="", remote_flag=None,
            )
        time.sleep(DELAY)


# ---------------- PageUp "Careers Site" platform (same as WA Gov; e.g. Virgin Australia, Nine) ----------------
def pageup_site(host, employer):
    seen = set()
    for kw in KEYWORDS:
        h = get(f"https://{host}/jobs/search?" + urllib.parse.urlencode({"query": kw})).decode("utf8", "ignore")
        for c in h.split('job-search-results-card')[1:]:
            m = re.search(r'href="(https://%s/jobs/(?!search)[^"]+)"[^>]*>([^<]+)</a>' % re.escape(host), c)
            if not m:
                continue
            link, title = m.group(1), html.unescape(m.group(2)).strip()
            if link in seen or not candidate(title):
                continue
            seen.add(link)
            def span(cls):
                mm = re.search(r'job-component-%s".*?<span[^>]*>\s*(.*?)\s*</span>' % cls, c, re.S)
                return html.unescape(re.sub(r"<[^>]+>", "", mm.group(1))).strip() if mm else ""
            time.sleep(DELAY)
            desc, ld = "", {}
            try:
                d = get(link).decode("utf8", "ignore")
                ld = jsonld_job(d) or {}
                main = re.search(r'<div class="[^"]*job-description[^"]*"[^>]*>(.*?)</section>', d, re.S) or re.search(r"<main[^>]*>(.*?)</main>", d, re.S)
                desc = ld.get("description") or (strip_html(main.group(1))[:12000] if main else "")
            except Exception:
                pass
            yield dict(
                source="pageup-site", source_id="ps-" + link.rsplit("/", 1)[-1], employer=employer, title=title, url=link,
                location=ld.get("location") or span("location"), description=desc, posted=ld.get("posted", ""),
                employment_type=ld.get("employment_type") or span("employment-type"), workplace=ld.get("workplace", ""),
                salary_text=ld.get("salary_text") or span("salary"), remote_flag=None,
            )
        time.sleep(DELAY)


# ---------------- Cornerstone OnDemand career sites (e.g. NSW Government "nswconnect") ----------------
def cornerstone(tenant, site_id, employer, host=None):
    """Uses the same public search the career site's own page calls, with the page's anonymous token."""
    host = host or f"{tenant}.csod.com"
    home = f"https://{host}/ux/ats/careersite/{site_id}/home?c={tenant}"
    page = get(home).decode("utf8", "ignore")
    tok = re.search(r'"token"\s*:\s*"([^"]+)"', page)
    api = re.search(r'"endpoints"\s*:\s*\{[^}]*?"([a-z0-9-]*\.?api\.csod\.com)', page) or re.search(r'https://([a-z0-9-]+\.api\.csod\.com)', page)
    if not tok:
        raise RuntimeError("no public token on career site page")
    api_host = api.group(1) if api else "us.api.csod.com"
    culture = re.search(r'"cultureID"\s*:\s*(\d+)', page)
    seen = set()
    for kw in KEYWORDS:
        body = {"careerSiteId": int(site_id), "careerSitePageId": int(site_id), "pageNumber": 1, "pageSize": 100,
                "cultureId": int(culture.group(1)) if culture else 1, "searchText": kw, "cultureName": "en-US",
                "states": [], "countryCodes": [], "cities": [], "placeID": "", "radius": None, "postingsWithinDays": None,
                "customFieldCheckboxKeys": [], "customFieldDropdowns": [], "customFieldRadios": []}
        d = json.loads(get(f"https://{api_host}/rec-job-search/external/jobs", data=json.dumps(body).encode(),
                           headers={"Content-Type": "application/json", "Accept": "application/json",
                                    "Authorization": "Bearer " + tok.group(1)}))
        for r in (d.get("data") or {}).get("requisitions", []):
            rid = str(r.get("requisitionId"))
            if rid in seen or not candidate(r.get("displayJobTitle")):
                continue
            seen.add(rid)
            locs = r.get("locations") or []
            loc = "; ".join(", ".join(x for x in [l.get("city"), l.get("state"), l.get("country")] if x) for l in locs)
            yield dict(
                source="cornerstone", source_id=f"cs-{tenant}-{rid}", employer=_agency(r.get("externalDescription") or "", employer),
                title=r.get("displayJobTitle", ""),
                url=f"https://{host}/ux/ats/careersite/{site_id}/home/requisition/{rid}?c={tenant}",
                location=loc or "NSW", description=strip_html(r.get("externalDescription", "") or ""),
                posted=(r.get("postingEffectiveDate") or "")[:10], employment_type="", workplace="", salary_text="", remote_flag=None,
            )
        time.sleep(DELAY)


def _agency(desc, default):
    """NSW Government's shared careers site covers many agencies: name the one in the ad when we can."""
    m = re.search(r"\b(Department of (?:[A-Z][A-Za-z]+|and|&|the|of)(?: (?:[A-Z][A-Za-z]+|and|&|the|of))*|Service NSW|Revenue NSW|"
                  r"Transport for NSW|NSW Health|Treasury|Premier's Department|Cabinet Office|Spatial Services|SafeWork NSW|"
                  r"Fair Trading|Digital\.NSW|Data\.NSW)", strip_html(desc))
    name = m.group(1).rstrip(" ,") if m else default
    return name if "NSW" in name or name == default else f"{name} (NSW)"


# ---------------- ELMO Talent career portals (e.g. Anglicare WA) ----------------
def elmo(host, portal, employer):
    base = f"https://{host}/careers/{portal}"
    seen, page = {}, 1
    while page <= 20:
        h = get(f"{base}/jobs" + (f"?page={page}" if page > 1 else "")).decode("utf8", "ignore")
        new = 0
        for jid, title in re.findall(r'/job/view/(\d+)[^>]*>\s*([^<]{3,150})<', h):
            if jid not in seen:
                seen[jid] = html.unescape(title).strip()
                new += 1
        if not new or "page=%d" % (page + 1) not in h:
            break
        page += 1
        time.sleep(DELAY)
    for jid, title in seen.items():
        if not candidate(title):
            continue
        time.sleep(DELAY)
        url = f"{base}/job/view/{jid}"
        try:
            d = get(url).decode("utf8", "ignore")
        except Exception:
            d = ""
        ld = jsonld_job(d) or {}
        body = re.search(r'<div[^>]+class="[^"]*(?:job-description|jobDescription|description)[^"]*"[^>]*>(.*?)</div>\s*</div>', d, re.S)
        loc = re.search(r"Location[^<]*</[^>]+>\s*(?:<[^>]+>\s*)*([^<]{2,80})<", d)
        wt = re.search(r"(?:Work Type|Employment Type)[^<]*</[^>]+>\s*(?:<[^>]+>\s*)*([^<]{2,60})<", d)
        yield dict(
            source="elmo", source_id=f"elmo-{host.split('.')[0]}-{jid}", employer=employer, title=title, url=url,
            location=ld.get("location") or (strip_html(loc.group(1)) if loc else ""),
            description=ld.get("description") or (strip_html(body.group(1)) if body else strip_html(d)[:6000]),
            posted=ld.get("posted", ""), employment_type=ld.get("employment_type") or (strip_html(wt.group(1)) if wt else ""),
            workplace="", salary_text=ld.get("salary_text", ""), remote_flag=None,
        )


# ---------------- WordPress job boards (public /wp-json/wp/v2/job route, e.g. Beacham Group) ----------------
def wp_jobs(site, employer):
    places = {}
    try:
        for t in get_json(f"{site}/wp-json/wp/v2/job_location?per_page=100"):
            places[t["id"]] = html.unescape(t.get("name", ""))
    except Exception:
        pass
    for page in range(1, 11):
        try:
            items = get_json(f"{site}/wp-json/wp/v2/job?per_page=100&page={page}")
        except urllib.error.HTTPError:
            break
        if not items:
            break
        for j in items:
            title = html.unescape(strip_html((j.get("title") or {}).get("rendered", "")))
            if not candidate(title):
                continue
            locs = [places.get(i, "") for i in (j.get("job_location") or [])]
            yield dict(
                source="wordpress", source_id=f"wp-{site.split('/')[2]}-{j['id']}", employer=employer, title=title,
                url=j.get("link", ""), location=", ".join(l for l in locs if l) or "Perth, WA",
                description=strip_html((j.get("content") or {}).get("rendered", "")), posted=(j.get("date") or "")[:10],
                employment_type="", workplace="", salary_text="", remote_flag=None,
            )
        time.sleep(DELAY)


def listing_site(listing, link_re, employer, source="careers-site", max_pages=15):
    """Generic connector for careers sites that list jobs as plain links and put
    a JSON-LD JobPosting on each job page. listing may contain {page}."""
    seen, base = set(), re.match(r"https?://[^/]+", listing).group(0)
    for page in range(1, max_pages + 1):
        url = listing.format(page=page) if "{page}" in listing else listing
        try:
            b = get(url, tries=2).decode("utf8", "ignore")
        except Exception:
            break
        links = [l for l in dict.fromkeys(re.findall(link_re, b)) if l not in seen]
        if not links:
            break
        for l in links:
            seen.add(l)
            full = l if l.startswith("http") else base + l
            slug = re.sub(r"[-_/]+", " ", l.split("?")[0])
            # Links that carry the job title can be pre-filtered; bare numeric links must be opened.
            if re.search(r"[a-z]{4,}", l.rstrip("/").rsplit("/", 1)[-1], re.I) and not candidate(slug):
                continue
            time.sleep(DELAY)
            try:
                d = get(full, tries=2).decode("utf8", "ignore")
            except Exception:
                continue
            ld = jsonld_job(d)
            if not ld or not candidate(ld.get("title", "")):
                continue
            yield dict(source=source, source_id=source + "-" + l.rstrip("/").rsplit("/", 1)[-1][:60],
                       employer=ld.get("employer") or employer, title=ld["title"], url=full,
                       location=ld.get("location", ""), description=ld.get("description", ""),
                       posted=ld.get("posted", ""), employment_type=ld.get("employment_type", ""),
                       workplace="", salary_text=ld.get("salary_text", ""), remote_flag=None)
        if "{page}" not in listing:
            break
        time.sleep(DELAY)


def sf_classic(host, company, employer):
    """Older SuccessFactors career sites (careerN.successfactors.com) publish an XML list of every job."""
    raw = get(f"https://{host}/career?" + urllib.parse.urlencode({"company": company, "career_ns": "job_listing_summary", "resultType": "XML"}))
    root = ET.fromstring(raw)
    for j in root.iter("Job"):
        title = (j.findtext("JobTitle") or "").strip()
        if not candidate(title):
            continue
        rid = (j.findtext("ReqId") or "").strip()
        etype = ""
        for f in j:
            if (f.findtext("label") or "").lower() == "employment type":
                etype = f.findtext("value") or ""
        loc = re.sub(r"\s*\(AU-\d+\)", ", Australia", (j.findtext("Location") or "").strip())
        yield dict(source="sf-classic", source_id=f"sfc-{company}-{rid}", employer=employer, title=title,
                   url=f"https://{host}/career?" + urllib.parse.urlencode({"company": company, "career_ns": "job_listing", "career_job_req_id": rid}),
                   location=loc, description=strip_html(j.findtext("Job-Description") or ""), posted="",
                   employment_type=etype, workplace="", salary_text="", remote_flag=None)
