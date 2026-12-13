import json, os, sys, re
import seo_pages
d = json.load(open("jobs.json"))
# Safety net: if a run finds almost nothing (a site outage, a block), stop here so yesterday's board stays up.
if d["count"] < 5:
    sys.exit(f"Only {d['count']} roles found - not publishing. Check the 'Scrape the job sites' step log.")
# ---------- Safety: everything below comes from other people's websites, so clean it before publishing ----------
import re as _re
# A link to an ad must be an ordinary web address. Anything else (e.g. "javascript:") could run code on our site.
d["jobs"] = [j for j in d["jobs"] if _re.match(r"https?://", str(j.get("url") or ""), _re.I)]
d["count"] = len(d["jobs"])


def clean_svg(path):
    """SVG logos are downloaded from employers' sites. An SVG can carry scripts that would run on our address if someone
    opened the file directly, so strip scripts, event handlers, embedded HTML and script links."""
    try:
        s = open(path, encoding="utf8", errors="ignore").read()
    except OSError:
        return
    c = _re.sub(r"<script\b.*?(</script\s*>|$)", "", s, flags=_re.I | _re.S)
    c = _re.sub(r"<foreignObject\b.*?(</foreignObject\s*>|$)", "", c, flags=_re.I | _re.S)
    c = _re.sub(r"<(iframe|embed|object|handler|listener)\b[^>]*>", "", c, flags=_re.I)
    c = _re.sub(r"\s+on[a-z]+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", c, flags=_re.I)
    c = _re.sub(r"(href|xlink:href)\s*=\s*([\"'])\s*(?:javascript|data|vbscript):[^\"']*\2", "", c, flags=_re.I)
    c = _re.sub(r"<!ENTITY[^>]*>", "", c, flags=_re.I)
    if c != s:
        open(path, "w", encoding="utf8").write(c)


for folder in ("logos", "assets"):
    for root, _, files in os.walk(folder):
        for f in files:
            if f.lower().endswith(".svg"):
                clean_svg(os.path.join(root, f))

# Attach a logo to each role when we have one for that employer (see fetch_logos.py).
domains = {k: v for k, v in json.load(open("employer_domains.json")).items() if not k.startswith("_")}
if os.path.exists("logos/guessed_domains.json"):   # websites fetch_logos.py worked out for employers not mapped yet
    domains = {**json.load(open("logos/guessed_domains.json")), **domains}
GOV_FALLBACK = {"vic-gov": "vic.gov.au"}   # a Victorian department with no logo of its own shows the Victorian Government's
for j in d["jobs"]:
    dom = domains.get(j["employer"])
    if not (dom and any(os.path.exists(f"logos/{dom}.{e}") for e in ("png", "svg", "jpg", "ico"))):
        dom = GOV_FALLBACK.get(j.get("source"), dom)
    j["logo"] = next((f"logos/{dom}.{ext}" for ext in ("png", "svg", "jpg", "ico") if dom and os.path.exists(f"logos/{dom}.{ext}")), "")

def white_only_svg(path):
    """True when an SVG logo only uses white, so it needs a dark tile to be visible."""
    if not path.endswith(".svg"):
        return False
    import re
    cols = {c.lower() for c in re.findall(r'(?:fill|stroke|stop-color)\s*[=:]\s*"?\s*(#[0-9a-fA-F]{3,8}|[a-zA-Z]+)', open(path, encoding="utf8", errors="ignore").read())}
    cols -= {"none", "null", "transparent", "currentcolor", "inherit"}
    return bool(cols) and cols <= {"#fff", "#ffffff", "white", "#ffffffff"}


for j in d["jobs"]:
    j["logo_dark"] = bool(j["logo"]) and white_only_svg(j["logo"])
data = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
import html as H, shutil
from datetime import datetime
# ---------- Search engines and link previews ----------
# SITE_URL is a repository variable. Leave it empty while the board lives on its GitHub address: every page is marked
# "noindex" and robots.txt blocks crawlers. Set it to the real address (e.g. https://designroles.com.au) at launch and
# the board becomes crawlable, with canonical links, a sitemap and Google for Jobs data.
SITE = os.environ.get("SITE_URL", "").strip().rstrip("/")
LIVE = bool(SITE)
BASE = SITE or "https://krustywan.github.io/designroles-au"
GC = os.environ.get("GOATCOUNTER_CODE", "").strip()          # visitor stats (goatcounter.com), optional
FEEDBACK_URL = os.environ.get("FEEDBACK_URL", "").strip()     # where the feedback form sends (e.g. Formspree), optional
DESC = ("Free board of design, research and content jobs in Australia: UX, product, service design, research, "
        "content design and more, gathered every morning from about 300 employers' own careers sites.")
e = lambda x: H.escape(str(x or ""), quote=True)
robots = '<meta name="robots" content="index, follow, max-snippet:-1">' if LIVE else '<meta name="robots" content="noindex, nofollow">'
analytics = f'<script data-goatcounter="https://{e(GC)}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>' if GC else ""

def head(title, desc, path, image="assets/og.jpg"):
    url = f"{BASE}/{path}"
    ICON = "/assets/" if LIVE else ("../assets/" if path.startswith("roles/") else "assets/")   # pages now live in sub-folders too
    return "\n".join(x for x in [
        f'<meta name="description" content="{e(desc)}">', robots,
        f'<link rel="canonical" href="{e(url)}">' if LIVE else "",
        '<meta name="theme-color" content="#120828">',
        f'<link rel="icon" href="{ICON}favicon.svg" type="image/svg+xml"><link rel="icon" href="{ICON}favicon-48.png" sizes="48x48" type="image/png">'
        f'<link rel="apple-touch-icon" href="{ICON}apple-touch-icon.png">',
        '<meta property="og:type" content="website">', '<meta property="og:site_name" content="DesignRoles AU">',
        f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{e(url)}">', f'<meta property="og:image" content="{BASE}/{image}">',
        '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">', analytics] if x)

site_ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebSite", "name": "DesignRoles AU", "url": BASE + "/", "description": DESC, "inLanguage": "en-AU"},
    {"@type": "Organization", "name": "DesignRoles AU", "url": BASE + "/", "logo": BASE + "/assets/favicon.svg"}]}
noscript = "<noscript><ul>" + "".join(f'<li><a href="roles/{j["id"]}.html">{e(j["title"])} at {e(j["employer"])}, {e(j.get("location") or ", ".join(j.get("states") or []))}</a></li>' for j in d["jobs"]) + "</ul></noscript>"
index_head = head("DesignRoles AU · Design, research and content jobs in Australia", DESC, "") + \
    f'\n<script type="application/ld+json">{json.dumps(site_ld)}</script>'
page = (open("board_template.html").read().replace("__COIL__", "assets/coil.webp").replace("__DATA__", data)
        .replace("__HEAD__", index_head).replace("__FEEDBACK_URL__", FEEDBACK_URL).replace("</main>", noscript + "</main>", 1))
open("board.html", "w").write(page)

# ---------- A page per role: shareable, crawlable, with Google for Jobs data ----------
EMP = {"Permanent": "FULL_TIME", "Contract": "CONTRACTOR", "Fixed term": "TEMPORARY", "Part time": "PART_TIME",
       "Casual": "PER_DIEM", "Internship / Grad": "INTERN"}
UNIT = {"year": "YEAR", "day": "DAY", "hour": "HOUR", "month": "MONTH", "week": "WEEK"}
STATE = {"WA": "WA", "NSW": "NSW", "VIC": "VIC", "QLD": "QLD", "SA": "SA", "ACT": "ACT", "TAS": "TAS", "NT": "NT"}
shutil.rmtree("roles", ignore_errors=True); os.makedirs("roles")
ROLE_CSS = ("body{margin:0;font-family:Inter,system-ui,sans-serif;color:#18181b;background:#f4f4f5;line-height:1.5}"
            "header{background:linear-gradient(180deg,#06030d,#22104f);color:#fff;padding:20px max(16px,5vw)}header a{color:#fff;font-weight:650;text-decoration:none}"
            "main{max-width:760px;margin:0 auto;padding:28px max(16px,4vw) 48px}h1{font-size:clamp(28px,5vw,40px);line-height:1.1;letter-spacing:-.03em;margin:4px 0 8px}"
            ".k{color:#52525b;font-size:14px;margin:0}.e{font-size:18px;margin:0 0 20px}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;background:#fff;border:1px solid #e4e4e7;border-radius:16px;padding:16px;margin:0 0 20px}"
            "dt{font-size:13px;color:#52525b}dd{margin:0;font-weight:600}.btn{display:inline-block;background:#18181b;color:#fff;padding:14px 22px;border-radius:999px;text-decoration:none;font-weight:600}"
            ".all{display:inline-block;margin-left:16px;color:#5b21b6}.fine{font-size:14px;color:#52525b}")
urls = [(BASE + "/", d["generated"][:10])]
for j in d["jobs"]:
    states = [s for s in (j.get("states") or []) if s in STATE]
    m = re.match(r"^([A-Za-z .'-]+), (NSW|VIC|QLD|WA|SA|ACT|TAS|NT)$", j.get("location") or "")
    city = m.group(1) if m else ""   # a single "City, STATE" only (not "Multiple locations" or a bare state)
    remote = j.get("work_mode") == "Remote" or j.get("remote_apac")
    places = [{"@type": "Place", "address": {"@type": "PostalAddress", **({"addressLocality": city} if city and city.lower() not in ("remote", "australia") else {}),
                                              "addressRegion": s, "addressCountry": "AU"}} for s in states] or \
             [{"@type": "Place", "address": {"@type": "PostalAddress", "addressCountry": "AU"}}]
    posted = j.get("posted") or j.get("first_seen") or d["generated"][:10]
    ld = {"@context": "https://schema.org", "@type": "JobPosting", "title": j["title"],
          "description": f"<p>{e(j.get('summary') or j['title'] + ' at ' + j['employer'])}</p>",
          "datePosted": posted, "hiringOrganization": {"@type": "Organization", "name": j["employer"],
          **({"sameAs": "https://" + domains[j["employer"]]} if domains.get(j["employer"]) else {})},
          "jobLocation": places, "directApply": False, "url": f"{BASE}/roles/{j['id']}.html"}
    if remote:
        ld["jobLocationType"] = "TELECOMMUTE"; ld["applicantLocationRequirements"] = {"@type": "Country", "name": "Australia"}
    if EMP.get(j.get("employment")):
        ld["employmentType"] = EMP[j["employment"]]
    p = j.get("pay")
    if p and p.get("period") in UNIT and p.get("max"):
        ld["baseSalary"] = {"@type": "MonetaryAmount", "currency": "AUD", "value": {"@type": "QuantitativeValue",
                            "minValue": p.get("min") or p["max"], "maxValue": p["max"], "unitText": UNIT[p["period"]]}}
    loc = j.get("location") or ", ".join(j.get("states") or []) or "Australia"
    desc = f"{j['title']} at {j['employer']}, {loc}. {j.get('discipline', '')} role, {(j.get('work_mode') or '').lower()}. " + (j.get("summary") or "")[:160]
    fact = lambda k, v: f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" if v and v != "Not stated" else ""
    body = f"""<!DOCTYPE html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(j['title'])} at {e(j['employer'])} · DesignRoles AU</title>
{head(f"{j['title']} at {j['employer']}", desc, f"roles/{j['id']}.html")}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")}</script>
<style>{ROLE_CSS}</style>{seo_pages.MENU_HEAD if LIVE else ""}</head><body>
{seo_pages.menu("roles", d) if LIVE else ""}
<header><a href="../" style="display:inline-flex;align-items:center;gap:10px"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><defs><linearGradient id="bl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f1d4ff"/><stop offset="1" stop-color="#8b5cf6"/></linearGradient></defs><rect x="4" y="4" width="16" height="16" rx="6" fill="none" stroke="url(#bl)" stroke-width="4"/></svg>DesignRoles AU</a></header>
<main><p class="k">{e(j.get('discipline'))}{' · via a recruiter' if j.get('via_recruiter') else ''}</p>
<h1>{e(j['title'])}</h1><p class="e">{e(j['employer'])} · {e(loc)}</p>
<dl>{fact('Pay', p['display'] if p else '')}{fact('Work mode', j.get('work_mode'))}{fact('Work type', j.get('employment'))}{fact('Seniority', j.get('seniority'))}{fact('Posted', posted)}</dl>
<p>{e(j.get('summary') or '')}</p>
{'<p class="fine"><a href="https://www.adzuna.com.au/" rel="noopener">Jobs</a> by Adzuna</p>' if j.get('source') == 'adzuna' else ''}
<p><a class="btn" href="{e(j['url'])}" rel="noopener">{'View the full ad' if j.get('source') == 'adzuna' else f"View the full ad on {e(j['employer'])}'s site"}</a><a class="all" href="../#role={j['id']}">See it on the board</a></p>
<p class="fine">DesignRoles AU lists design, research and content roles from Australian employers' own careers sites, updated every morning. Always apply through the employer's original ad.</p>
</main></body></html>"""
    open(f"roles/{j['id']}.html", "w").write(body)
    urls.append((f"{BASE}/roles/{j['id']}.html", posted))

# ---------- Landing pages, About and the list of all roles (see seo_pages.py) ----------
extra, browse = seo_pages.build(d, BASE, LIVE, head, e)
urls[1:1] = extra   # after the home page, before the role pages
home = open("board.html").read().replace("<!--BROWSE-->", browse, 1)   # read first: opening to write empties the file
open("board.html", "w").write(home)

# ---------- robots.txt, sitemap and llms.txt ----------
open("robots.txt", "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n" if LIVE else "User-agent: *\nDisallow: /\n")
if LIVE:
    open("sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"<url><loc>{e(u)}</loc><lastmod>{m}</lastmod></url>\n" for u, m in urls) + "</urlset>\n")
elif os.path.exists("sitemap.xml"):
    os.remove("sitemap.xml")
discs = {}
for j in d["jobs"]:
    discs[j.get("discipline")] = discs.get(j.get("discipline"), 0) + 1
open("llms.txt", "w").write(f"""# DesignRoles AU

> {DESC}

DesignRoles AU is a free, independent job board for Australia. Every morning it checks about 300 employers' careers sites
and the WA, Queensland, SA, NT, Victorian and federal government job boards, and keeps only design, research and content roles.
Each role links to the employer's original ad. Updated {d['generated']} AWST, with {d['count']} live roles.

Disciplines: {', '.join(f'{k} ({v})' for k, v in sorted(discs.items(), key=lambda x: -x[1]) if k)}.

## Pages
- [Search the board]({BASE}/): searchable and filterable by discipline, seniority, location, work mode and pay
- [About and FAQ]({BASE}/about/): what the board is, where roles come from, how often it updates
- [Jobs by discipline and location]({BASE}/jobs/): e.g. {BASE}/jobs/ux-ui-product/ or {BASE}/jobs/perth/
- [All live roles]({BASE}/roles/): one page per role, newest first
- [Open data]({BASE}/jobs.json): every live role as JSON, refreshed daily

## Jobs by discipline
""" + "".join(f"- [{n} jobs]({BASE}/jobs/{s}/): {b}\n" for n, s, b in seo_pages.DISCIPLINES if discs.get(n)) + """
## Jobs by location
""" + "".join(f"- [{h}]({BASE}/jobs/{s}/)\n" for c, s, h, _ in seo_pages.PLACES if any(seo_pages._in_place(j, c) for j in d["jobs"])))
print("board.html", len(data), "bytes of data,", d["count"], "roles,", sum(1 for j in d["jobs"] if j["logo"]), "with logos")
nologo = sorted({j["employer"] for j in d["jobs"] if not j["logo"]})
if nologo:
    print("::warning::Roles without a logo, from: " + ", ".join(nologo))
