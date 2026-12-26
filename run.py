"""Run every connector, keep Australian design/research roles, tag them and write jobs.json.

Usage: python3 run.py            (all sources in sources.json)
"""
import os
import json, time, re, sys, traceback, hashlib
import summarise
import connectors as C
import tagger as T

SRC = json.load(open("sources.json"))
log = []


def tasks():
    """Every source as (name, sector, a function that yields its jobs)."""
    t = []
    for tok, emp, sec in SRC.get("greenhouse", []):
        t.append((f"greenhouse/{tok}", sec, lambda tok=tok, emp=emp: C.greenhouse(tok, emp)))
    for tok, emp, sec in SRC.get("lever", []):
        t.append((f"lever/{tok}", sec, lambda tok=tok, emp=emp: C.lever(tok, emp)))
    for tok, emp, sec in SRC.get("ashby", []):
        t.append((f"ashby/{tok}", sec, lambda tok=tok, emp=emp: C.ashby(tok, emp)))
    for tok, emp, sec in SRC.get("smartrecruiters", []):
        t.append((f"smartrecruiters/{tok}", sec, lambda tok=tok, emp=emp: C.smartrecruiters(tok, emp)))
    for pid, brand, emp, sec in SRC.get("pageup", []):
        t.append((f"pageup/{pid}", sec, lambda pid=pid, brand=brand, emp=emp: C.pageup(pid, brand, emp)))
    for host, tenant, site, emp, sec in SRC.get("workday", []):
        t.append((f"workday/{tenant}", sec, lambda h=host, te=tenant, si=site, emp=emp: C.workday(h, te, si, emp)))
    for host, site, emp, sec in SRC.get("oracle", []):
        t.append((f"oracle/{host.split('.')[0]}/{emp}", sec, lambda h=host, si=site, emp=emp: C.oracle(h, si, emp)))
    for org, emp, sec in SRC.get("vic_jobtools", []):
        t.append((f"vic-jobtools/{org}", sec, lambda o=org, emp=emp: C.vic_jobtools(o, emp)))
    for acct, emp, sec in SRC.get("workable", []):
        t.append((f"workable/{acct}", sec, lambda a=acct, emp=emp: C.workable(a, emp)))
    for board, emp, sec in SRC.get("gem", []):
        t.append((f"gem/{board}", sec, lambda b=board, emp=emp: C.gem(b, emp)))
    for key, page, emp, sec in SRC.get("jobadder", []):
        t.append((f"jobadder/{emp}", sec, lambda k=key, p=page, emp=emp: C.jobadder(k, p, emp)))
    if SRC.get("atlassian"):
        t.append(("atlassian", "Tech", C.atlassian))
    for host, emp, sec in SRC.get("teamtailor", []):
        t.append((f"teamtailor/{host}", sec, lambda h=host, emp=emp: C.teamtailor(h, emp)))
    for host, section, portal, emp, sec in SRC.get("taleo", []):
        t.append((f"taleo/{host}", sec, lambda h=host, s=section, p=portal, emp=emp: C.taleo(h, s, p, emp)))
    for co, emp, sec in SRC.get("bamboohr", []):
        t.append((f"bamboohr/{co}", sec, lambda c=co, emp=emp: C.bamboohr(c, emp)))
    for host, emp, sec, loc in SRC.get("successfactors", []):
        t.append((f"successfactors/{host}", sec, lambda h=host, emp=emp, loc=loc: C.sf_rss(h, emp, loc)))
    for host, emp, sec in SRC.get("radancy", []):
        t.append((f"radancy/{host}", sec, lambda h=host, emp=emp: C.radancy(h, emp)))
    for base, emp, sec in SRC.get("avature", []):
        t.append((f"avature/{base.split('/')[2]}", sec, lambda b=base, emp=emp: C.avature(b, emp)))
    for home, emp, sec in SRC.get("phenom", []):
        t.append((f"phenom/{home.split('/')[2]}", sec, lambda h=home, emp=emp: C.phenom(h, emp)))
    for host, emp, sec in SRC.get("pageup_site", []):
        t.append((f"pageup-site/{host}", sec, lambda h=host, emp=emp: C.pageup_site(h, emp)))
    for host, portal, emp, sec in SRC.get("elmo", []):
        t.append((f"elmo/{host}", sec, lambda h=host, po=portal, emp=emp: C.elmo(h, po, emp)))
    for site, emp, sec in SRC.get("wordpress", []):
        t.append((f"wordpress/{site.split('/')[2]}", sec, lambda si=site, emp=emp: C.wp_jobs(si, emp)))
    for listing, link_re, emp, sec, src, *pages in SRC.get("careers_site", []):
        t.append((f"{src}/{emp}", sec, lambda l=listing, r=link_re, emp=emp, src=src, mp=(pages or [15])[0]: C.listing_site(l, r, emp, src, mp)))
    for host, company, emp, sec in SRC.get("sf_classic", []):
        t.append((f"sf-classic/{company}", sec, lambda h=host, co=company, emp=emp: C.sf_classic(h, co, emp)))
    for tenant, site, emp, sec in SRC.get("cornerstone", []):
        t.append((f"cornerstone/{tenant}", sec, lambda te=tenant, si=site, emp=emp: C.cornerstone(te, si, emp)))
    for key, fn in (("vic_gov", C.vic_gov_or_cache), ("sa_gov", C.sa_gov), ("nt_gov", C.nt_gov), ("aps_gazette", C.aps_gazette), ("qld_gov", C.qld_gov), ("wa_gov", C.wa_gov)):
        if SRC.get(key):
            t.append((key.replace("_", "-"), "Government", fn))
    if SRC.get("remotive"):
        t.append(("remotive", "Remote", C.remotive))
    if adzuna_day():
        t.append(("adzuna", "", C.adzuna))
    return t


ADZUNA_EVERY = 3   # check Adzuna every 3rd morning: about 10 checks (20 calls) a month


def adzuna_day():
    """Adzuna's key allows very few calls, so only the scheduled morning run uses it, every ADZUNA_EVERY days.
    Manual runs never do. Set ADZUNA_NOW=1 to force a check (uses 2 calls)."""
    if not (os.environ.get("ADZUNA_APP_ID") and os.environ.get("ADZUNA_APP_KEY")):
        return False
    if os.environ.get("ADZUNA_NOW"):
        return True
    day = time.gmtime(time.time() + 8 * 3600).tm_yday
    return os.environ.get("GITHUB_EVENT_NAME") == "schedule" and day % ADZUNA_EVERY == 0


def collect():
    """Run sources side by side (8 at a time). Each source still pauses between its own requests."""
    import concurrent.futures as cf

    def run_one(task):
        name, sector, fn = task
        got = []
        try:
            for j in fn():
                j["sector"] = sector
                j["_task"] = name
                got.append(j)
            return got, f"ok   {name}: {len(got)} candidates"
        except Exception as e:
            FAILED.add(name)
            return got, f"FAIL {name}: {type(e).__name__} {str(e)[:120]}"

    # Workday sites share servers and rate-limit us, so they're read one employer at a time on their own lane,
    # while everything else runs 8 at a time.
    all_tasks = list(tasks())
    wd = [t for t in all_tasks if t[0].startswith("workday/")]
    if os.environ.get("SKIP_WORKDAY"):
        # Workday is read once a day, by the morning run. Extra runs reuse the morning's Workday roles.
        SKIPPED.update(t[0] for t in wd)
        log.append(f"workday: skipped on this extra run ({len(wd)} employers); keeping the morning's roles")
        wd = []
    rest = [t for t in all_tasks if not t[0].startswith("workday/")]
    raw = []
    with cf.ThreadPoolExecutor(1) as lane, cf.ThreadPoolExecutor(8) as ex:
        a, b = lane.map(run_one, wd), ex.map(run_one, rest)
        for got, line in list(b) + list(a):
            raw += got
            log.append(line)
    return raw + manual_roles({j.get("source_id") for j in raw})


def manual_roles(have):
    """Roles added by hand (manual_roles.json), for ads on a site we can't read at the moment. Each one names the source
    it belongs to: as soon as that source can be read again, the source decides whether the role is still open.
    Until then it stays up to its show_until date."""
    today, out = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600)), []
    for m in json.load(open("manual_roles.json")):
        if m["show_until"] < today or m["source_id"] in have or m["task"] not in FAILED | SKIPPED:
            continue
        out.append(dict(m, _task="manual", workplace=m.get("workplace", ""), salary_text="", remote_flag=None))
    log.append(f"added by hand: {len(out)} roles")
    return out


FAILED = set()   # sources that could not be read this run
SKIPPED = set()  # sources deliberately not read this run


# Employers whose ads never go on the board (e.g. ones that repost other companies' ads under their own name).
try:
    HIDDEN = {k for k in json.load(open("hidden_employers.json")) if not k.startswith("_")}
except FileNotFoundError:
    HIDDEN = set()


def build(raw):
    out, seen = [], set()
    raw = [j for j in raw if (j.get("employer") or (j.get("_reuse") or {}).get("employer") or "").strip() not in HIDDEN]
    raw = sorted(raw, key=lambda j: j.get("source") == "adzuna")   # Adzuna last: the employer's own ad wins a duplicate
    for j in raw:
        title = re.sub(r"\s+", " ", j["title"]).strip()
        if j.get("_reuse"):
            # Already on yesterday's board: keep it as it was, unless today's taxonomy now rules it out.
            prev = dict(j["_reuse"], task=j.get("_task", ""))
            prev.pop("carried", None)
            if T.discipline(title, prev.get("summary", "")) and still_in_scope(prev) and prev["id"] not in {o["id"] for o in out}:
                out.append(prev)
            continue
        disc = T.discipline(title, j.get("description", ""))
        if not disc:
            continue
        # A location that is only a work mode ("Hybrid", "Remote") on an Australian employer's site.
        if re.fullmatch(r"\s*(hybrid|remote|flexible|on-?site|multiple locations)\s*", j["location"] or "", re.I) and j["source"] in ("workday", "oracle", "successfactors", "pageup", "pageup-site", "avature", "radancy", "phenom", "livehire", "sf-classic", "vic-jobtools", "bamboohr", "sa-gov", "nt-gov", "teamtailor", "taleo", "workable", "atlassian"):
            j["workplace"] = j.get("workplace") or j["location"].strip().title()
            j["location"] = ""
        # An Australian employer's own careers site with no location on the ad: assume Australia.
        if not (j["location"] or "").strip() and j["source"] in ("workday", "oracle", "successfactors", "pageup", "pageup-site", "avature", "radancy", "phenom", "livehire", "sf-classic", "vic-jobtools", "bamboohr", "sa-gov", "nt-gov", "teamtailor", "taleo", "workable", "atlassian"):
            j["location"] = "Australia"
        if (T.TITLE_OVERSEAS_RE.search(title) and not T.AU_RE.search(title)) or T.overseas_place(title):
            continue  # the title itself names an overseas place, e.g. "(w/m/d) (Eschborn / Frankfurt, DE)"
        if j["source"] not in ("wa-gov", "vic-gov", "qld-gov") and not T.in_scope_location(j["location"], j.get("workplace", ""), j.get("description", "")):
            continue
        if j.pop("_needs_detail", False):
            try:
                time.sleep(C.DELAY)
                C.wa_gov_detail(j)
            except Exception:
                pass
        desc = j.get("description", "")
        if j.get("sector") in ("Construction", "Mining") and re.search(r"design (manager|coordinator|engineer)|design lead\b(?!.*(experience|service|human|digital))", title, re.I) \
                and not T.OVERRIDE.search(title):
            continue  # "design manager" etc. means engineering design in these industries
        # De-duplicate the same role found in two places (e.g. an agency site and the APS Gazette).
        norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
        emp_key, t_key = norm(j["employer"])[:12], norm(title)
        # Same title, or the same role listed by two different sources with one title extending the other.
        if any(e == emp_key and (t == t_key or (src != j["source"] and (t.startswith(t_key[:20]) or t_key.startswith(t[:20]))))
               for e, t, src in seen):
            continue
        seen.add((emp_key, t_key, j["source"]))
        # Adzuna roles must link through Adzuna's own redirect_url (its terms), so it isn't checked or rewritten.
        # Nor are roles added by hand: the site that refuses us would make a good link look broken
        url, link_type = (j["url"], "ad") if j["source"] == "adzuna" or j.get("_task") == "manual" else C.resolve_link(j)
        if re.search(r"internalcareers|internaljobs|/internal", url, re.I):
            continue  # staff-only job boards: not open to the public
        time.sleep(0.3)
        p = T.pay(j.get("salary_text", ""), desc)
        st = T.states_of(j["location"]) or (["WA"] if j["source"] == "wa-gov" else ["VIC"] if j["source"] == "vic-gov" else ["QLD"] if j["source"] == "qld-gov" else [])
        mode = T.work_mode(j["location"], j.get("workplace", ""), desc)
        out.append(dict(
            id=hashlib.md5(j["source_id"].encode()).hexdigest()[:10],
            title=title, employer=j["employer"], sector=j.get("sector", ""),
            discipline=disc, seniority=T.seniority(title, desc),
            people_leader=T.people_leader(title, desc),
            location=j["location"] or ", ".join(st), location_raw=j["location"] or "", states=st,
            remote_apac=(mode == "Remote" and not st),
            work_mode=mode, employment=T.employment(j.get("employment_type", ""), title, desc),
            pay=p, via_recruiter=T.via_recruiter(j["employer"], desc),
            posted=j.get("posted", ""), url=url, link_type=link_type, source=j["source"],
            summary=T.summary(desc), task=j.get("_task", ""),
        ))
        DESCS[out[-1]["id"]] = desc
    return out


DESCS = {}   # full ad text by role id, used for AI summaries and not published

# Read yesterday's board from the live site address (SITE_URL), so it keeps
# working if the GitHub username changes. Falls back to the GitHub Pages address.
PREVIOUS = ((os.environ.get("SITE_URL") or "").strip().rstrip("/")
            or "https://krustywan.github.io/designroles-au") + "/jobs.json"


PREV_AI = {}   # AI summaries already on the published board


def load_previous():
    try:
        return json.loads(C.get(PREVIOUS, tries=2))
    except Exception as e:
        log.append(f"previous board: could not read it ({e})")
        return None


def still_in_scope(j):
    """Re-check a role kept from yesterday's board against today's location rules."""
    if (T.TITLE_OVERSEAS_RE.search(j["title"]) and not T.AU_RE.search(j["title"])) or T.overseas_place(j["title"]):
        return False
    if j.get("source") in ("wa-gov", "vic-gov", "qld-gov"):
        return True
    return T.in_scope_location(j.get("location", ""), j.get("work_mode", ""), j.get("summary", ""))


def carry_over(jobs, old):
    """A site that blocked us today keeps yesterday's roles, for up to 3 runs in a row, so a bad day doesn't empty it."""
    if not old:
        return
    have, n = {j["id"] for j in jobs}, 0
    keys = {(re.sub(r"[^a-z0-9]", "", j["employer"].lower())[:12], re.sub(r"[^a-z0-9]", "", j["title"].lower())) for j in jobs}
    for j in old.get("jobs", []):
        if j["id"] in have:
            continue
        if not (T.discipline(j["title"], j.get("summary", "")) and still_in_scope(j)):
            continue  # today's rules rule it out (e.g. an overseas role kept from before a rule change)
        if (j.get("employer") or "").strip() in HIDDEN:
            continue
        if j.get("source") == "adzuna":
            if (j.get("location") or "Australia") in ("Australia", C.NO_PLACE):   # kept from before the ad's own city was read
                where = C.place_from_text(j["title"] + " " + (j.get("summary") or ""))
                j = dict(j, location=where or C.NO_PLACE, states=T.states_of(where) if where else [])
            age = (time.time() - time.mktime(time.strptime((j.get("posted") or j.get("first_seen") or "2000-01-01")[:10], "%Y-%m-%d"))) / 86400
            k = (re.sub(r"[^a-z0-9]", "", C.company_name(j["employer"]).lower())[:12], re.sub(r"[^a-z0-9]", "", j["title"].lower()))
            if age <= 30 and k not in keys:
                jobs.append(dict(j)); n += 1
            continue
        if j.get("task") in SKIPPED:
            jobs.append(dict(j)); n += 1
        elif j.get("task") in FAILED and j.get("carried", 0) < 3:
            jobs.append(dict(j, carried=j.get("carried", 0) + 1)); n += 1
    if n:
        log.append(f"carried over {n} roles from sites not read today")


def remember_first_seen(jobs, today, old):
    """Give every role the date we first saw it, by reading yesterday's published board.
    Roles that were already on the board before we tracked this get their posted date (or none)."""
    prev, by_url = {}, {}
    try:
        if old is None:
            raise RuntimeError("no previous board")
        for j in old.get("jobs", []):
            prev[j["id"]] = by_url[j["url"]] = j["first_seen"] if "first_seen" in j else (j.get("posted") or "")
            if j.get("ai"):
                PREV_AI[j["id"]] = j["ai"]
        log.append(f"first-seen dates: read {len(prev)} roles from the published board")
    except Exception as e:
        log.append(f"first-seen dates: could not read the published board ({e}); new roles dated today")
    for j in jobs:
        j["first_seen"] = prev.get(j["id"], by_url.get(j["url"], today))


if __name__ == "__main__":
    t0 = time.time()
    old = load_previous()
    if old:
        C.PREV_ROLES.update({j["id"]: j for j in old.get("jobs", [])})
    raw = collect()
    json.dump(raw, open("raw.json", "w"))
    jobs = build(raw)
    perth = time.gmtime(time.time() + 8 * 3600)  # GitHub's computers run on UTC; the board shows Perth time
    carry_over(jobs, old)
    for j in jobs:   # roles kept from an earlier board follow today's categories
        j["discipline"] = T.current_discipline(j["discipline"], j["title"], j.get("summary", ""))
    for j in jobs:   # one format everywhere: "City, STATE" (the ad's own wording stays in location_raw, for search)
        raw = j.get("location_raw") or j.get("location") or ""
        j["location_raw"] = raw
        j["location"] = T.display_location(raw, j.get("states"), remote=bool(j.get("remote_apac")))
    remember_first_seen(jobs, time.strftime("%Y-%m-%d", perth), old)
    summarise.add_summaries(jobs, DESCS, PREV_AI, log)
    jobs.sort(key=lambda x: x["posted"] or x["first_seen"] or "", reverse=True)
    json.dump(dict(generated=time.strftime("%Y-%m-%d %H:%M", perth), count=len(jobs), jobs=jobs),
              open("jobs.json", "w"), indent=1)
    json.dump(dict(date=time.strftime("%Y-%m-%d", perth), failed=sorted(FAILED)), open("health.json", "w"))
    print("\n".join(log))
    print(f"raw candidates: {len(raw)}  kept: {len(jobs)}  in {time.time()-t0:.0f}s")
