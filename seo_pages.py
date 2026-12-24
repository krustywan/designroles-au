"""Static pages for search engines and AI answer engines, built each morning with the board.

- /jobs/                          every discipline and location, with live counts
- /jobs/<discipline>/             e.g. /jobs/ux-ui-product/
- /jobs/<location>/               e.g. /jobs/perth/
- /jobs/<discipline>/<location>/  only when it has at least MIN_COMBO roles (fewer would be a thin page)
- /about/                         what the board is, with a short FAQ
- /roles/                         every live role

AI crawlers (GPTBot, ClaudeBot, PerplexityBot) don't run JavaScript, so everything here is plain HTML.
A page with no roles today still exists (links to it keep working) but asks not to be indexed.
"""
import json, os, shutil, urllib.parse
from collections import Counter

MIN_COMBO = 3

DISCIPLINES = [  # (name on the board, address, one-line explanation for readers and answer engines)
    ("UX, UI & product", "ux-ui-product", "UX, UI, product and interaction designers who shape digital products and services."),
    ("Strategic & service design", "strategic-service-design", "Service designers, strategic designers and business designers who shape end-to-end services and experiences."),
    ("Customer experience (CX)", "customer-experience", "CX leads, voice of customer specialists, journey managers and customer experience strategists who improve how customers experience an organisation."),
    ("Research", "research", "User researchers, design researchers and insights specialists who study how people behave and what they need."),
    ("Content", "content", "Content designers, UX writers and content strategists who make information clear and useful."),
    ("Visual & brand", "visual-brand", "Graphic, visual, brand and communication designers."),
    ("Systems & DesignOps", "systems-designops", "Design system, DesignOps and design technology roles that help design teams work at scale."),
    ("Accessibility", "accessibility", "Digital accessibility specialists, consultants, testers and inclusive design leads who make websites and apps work for everyone."),
    ("Leadership", "leadership", "Design managers, heads of design and design directors."),
]
MOVED = {"service-strategy-cx": "strategic-service-design"}   # old address -> new one, so links and search results keep working
PLACES = [  # (state code on the board, address, name in headings, name in sentences) - A to Z, Remote last
    ("SA", "adelaide", "Adelaide and SA", "Adelaide and South Australia"),
    ("QLD", "brisbane", "Brisbane and QLD", "Brisbane and Queensland"),
    ("ACT", "canberra", "Canberra", "Canberra and the ACT"),
    ("NT", "darwin", "Darwin and NT", "Darwin and the Northern Territory"),
    ("TAS", "hobart", "Hobart and TAS", "Hobart and Tasmania"),
    ("VIC", "melbourne", "Melbourne and VIC", "Melbourne and Victoria"),
    ("WA", "perth", "Perth and WA", "Perth and Western Australia"),
    ("NSW", "sydney", "Sydney and NSW", "Sydney and New South Wales"),
    ("Remote", "remote", "Remote", "remote roles open to people in Australia"),
]

CSS = ("body{margin:0;font-family:Inter,system-ui,sans-serif;color:#18181b;background:#f4f4f5;line-height:1.55}"
       "header{background:linear-gradient(180deg,#06030d,#22104f);color:#fff;padding:20px max(16px,5vw)}"
       "header a{color:#fff;font-weight:650;text-decoration:none;display:inline-flex;align-items:center;gap:10px}"
       "main{max-width:820px;margin:0 auto;padding:28px max(16px,4vw) 48px}"
       "nav.crumbs{font-size:14px;color:#52525b}nav.crumbs a{color:#5b21b6}"
       "h1{font-size:clamp(28px,5vw,40px);line-height:1.1;letter-spacing:-.03em;margin:10px 0 12px}h2{font-size:20px;margin:32px 0 10px}"
       ".lede{font-size:18px;margin:0 0 20px}.btn{display:inline-block;background:#18181b;color:#fff;padding:13px 20px;border-radius:999px;text-decoration:none;font-weight:600}"
       "ul.roles{list-style:none;padding:0;margin:20px 0;display:grid;gap:10px}"
       "ul.roles li{background:#fff;border:1px solid #e4e4e7;border-radius:14px;padding:14px 16px}"
       "ul.roles a{font-weight:650;color:#18181b}ul.roles .m{display:block;font-size:14px;color:#52525b}"
       "ul.links{padding-left:20px}ul.links a,p a,dd a{color:#5b21b6}.fine{font-size:14px;color:#52525b}"
       "dl.faq dt{font-weight:650;margin-top:18px}dl.faq dd{margin:4px 0 0}")
LOGO = ('<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><defs><linearGradient id="bl" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#f1d4ff"/><stop offset="1" stop-color="#8b5cf6"/></linearGradient></defs>'
        '<rect x="4" y="4" width="16" height="16" rx="6" fill="none" stroke="url(#bl)" stroke-width="4"/></svg>')


MENU_HEAD = '<link rel="stylesheet" href="/assets/menu.css"><script src="/assets/menu.js" defer></script>'


def menu(current, d):
    """The board's menu button and panel, for every static page. `current` marks the section you're in."""
    # The /jobs/ landing pages aren't in the menu: they're for search engines, reached from the footer and links
    links = [("roles", "/", "Find roles"), ("saved", "/#/saved", "Saved roles"), ("about", "/about/", "About")]
    items = "".join(f'<a href="{u}"{" aria-current=\"page\"" if k == current else ""}>{n}</a>' for k, u, n in links)
    return f"""<div class="menu" id="menu" hidden>
 <div class="mshade" id="mshade"></div>
 <div class="mpanel" role="dialog" aria-modal="true" aria-label="Menu" tabindex="-1">
  <svg class="mcurve" aria-hidden="true" preserveAspectRatio="none"><path id="mcurve"/></svg>
  <div class="mtop"></div>
  <div class="mbody" id="mbody">
   <div><p class="mlabel">Navigation</p><nav class="mlist" aria-label="Main">{items}</nav></div>
   <p class="mfoot" id="mfoot">{d['count']} roles · updated {_date(d['generated'][:10])}</p>
  </div>
 </div>
</div>
<button class="burger" id="burger" aria-label="Open menu" aria-haspopup="dialog" aria-expanded="false" aria-controls="menu"><span class="lines" aria-hidden="true"><i></i><i></i></span></button>"""


def _in_place(j, code):
    return (j.get("remote_apac") or j.get("work_mode") == "Remote") if code == "Remote" else code in (j.get("states") or [])


def _date(s):
    try:
        import datetime
        x = datetime.date.fromisoformat(s[:10])
        return f"{x.day} {x.strftime('%b %Y')}"
    except Exception:
        return s or ""


def build(d, BASE, LIVE, head, e):
    """Write the pages. Returns (sitemap entries [(url, date)], footer HTML for the board's home page)."""
    jobs, today = d["jobs"], d["generated"][:10]
    updated = _date(today)
    urls = []

    def page(path, title, desc, crumbs, body, ld, index=True, section="roles"):   # landing pages count as "Find roles"
        os.makedirs(path, exist_ok=True)
        rel = path.strip("/") + "/"
        meta = head(title, desc, rel)
        if not index:   # nothing to list today: keep the address working but out of search results
            meta = meta.replace('content="index, follow, max-snippet:-1"', 'content="noindex, follow"')
        trail = " › ".join(f'<a href="{u}">{e(n)}</a>' for n, u in crumbs[:-1]) + (" › " if len(crumbs) > 1 else "") + e(crumbs[-1][0])
        bc = {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(crumbs)]}
        graph = json.dumps({"@context": "https://schema.org", "@graph": [bc] + ld}, ensure_ascii=False).replace("</", "<\\/")
        open(os.path.join(path, "index.html"), "w").write(f"""<!DOCTYPE html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · DesignRoles AU</title>
{meta}
<script type="application/ld+json">{graph}</script>
<style>{CSS}</style>{MENU_HEAD}</head><body>
<header><a href="/">{LOGO}DesignRoles AU</a></header>
{menu(section, d)}
<main><nav class="crumbs" aria-label="Breadcrumb">{trail}</nav>
{body}
<p class="fine">DesignRoles AU is a free, independent board of design, research and content jobs in Australia, updated every morning from employers' own careers sites and government job boards. Always apply through the employer's original ad.</p>
</main></body></html>""")
        if index and LIVE:
            urls.append((BASE + "/" + rel, today))

    def role_list(rs):
        def item(j):
            bits = [j["employer"], j.get("location") or ", ".join(j.get("states") or []) or "Australia"]
            if j.get("pay"):
                bits.append(j["pay"]["display"])
            if j.get("work_mode") and j["work_mode"] != "Not stated":
                bits.append(j["work_mode"])
            if j.get("posted") or j.get("first_seen"):
                bits.append("posted " + _date(j.get("posted") or j.get("first_seen")))
            credit = ' · <a href="https://www.adzuna.com.au/" rel="noopener">Jobs</a> by Adzuna' if j.get("source") == "adzuna" else ""
            return f'<li><a href="/roles/{j["id"]}.html">{e(j["title"])}</a><span class="m">{e(" · ".join(bits))}{credit}</span></li>'
        return '<ul class="roles">' + "".join(item(j) for j in rs) + "</ul>"

    def item_list(rs):
        return {"@type": "ItemList", "numberOfItems": len(rs), "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/roles/{j['id']}.html", "name": f"{j['title']} at {j['employer']}"}
            for i, j in enumerate(rs)]}

    def employers_line(rs):
        top = [n for n, _ in Counter(j["employer"] for j in rs).most_common(4)]
        n = len({j["employer"] for j in rs})
        if not top:
            return ""
        names = ", ".join(top[:-1]) + (" and " + top[-1] if len(top) > 1 else top[0])
        return f" from {n} employer{'s' if n != 1 else ''}, including {names}" if n > len(top) else f" from {names}"

    def board_link(disc=None, code=None):
        q = {}
        if disc:
            q["d"] = disc
        if code:
            q["loc"] = code
        return "/?" + urllib.parse.urlencode(q) if q else "/"

    newest = lambda rs: sorted(rs, key=lambda j: j.get("posted") or j.get("first_seen") or "", reverse=True)
    for old in ("jobs", "about"):
        shutil.rmtree(old, ignore_errors=True)

    # ---------- /jobs/<discipline>/ and /jobs/<discipline>/<location>/ ----------
    disc_counts, place_counts, combos = {}, {}, []
    for name, slug, blurb in DISCIPLINES:
        rs = newest([j for j in jobs if j.get("discipline") == name])
        disc_counts[slug] = (name, len(rs))
        here = [(pl, [j for j in rs if _in_place(j, pl[0])]) for pl in PLACES]
        here_links = "".join(f'<li><a href="/jobs/{slug}/{pl[1]}/">{e(name)} jobs in {e(pl[2])}</a> ({len(x)})</li>'
                             for pl, x in here if len(x) >= MIN_COMBO)
        lede = (f"There are <strong>{len(rs)}</strong> {e(name)} roles open in Australia right now{e(employers_line(rs))}. "
                if rs else f"There are no {e(name)} roles on the board today. New roles are added every morning. ")
        page(f"jobs/{slug}", f"{name} jobs in Australia", f"{len(rs)} {name} jobs in Australia, updated {updated}. {blurb}",
             [("Home", "/"), ("Jobs", "/jobs/"), (f"{name} jobs", f"/jobs/{slug}/")],
             f"""<h1>{e(name)} jobs in Australia</h1>
<p class="lede">{lede}Updated {updated}.</p>
<p>{e(blurb)}</p>
<p><a class="btn" href="{e(board_link(disc=name))}">Search and filter these roles</a></p>
{role_list(rs)}
{f'<h2>By location</h2><ul class="links">{here_links}</ul>' if here_links else ''}""",
             [{"@type": "CollectionPage", "name": f"{name} jobs in Australia", "url": f"{BASE}/jobs/{slug}/", "dateModified": today,
               "about": blurb, "mainEntity": item_list(rs)}], index=bool(rs))
        for pl, x in here:
            if len(x) < MIN_COMBO:
                continue
            x = newest(x)
            combos.append((name, slug, pl, len(x)))
            page(f"jobs/{slug}/{pl[1]}", f"{name} jobs in {pl[2]}", f"{len(x)} {name} jobs in {pl[3]}, updated {updated}.",
                 [("Home", "/"), ("Jobs", "/jobs/"), (f"{name} jobs", f"/jobs/{slug}/"), (pl[2], f"/jobs/{slug}/{pl[1]}/")],
                 f"""<h1>{e(name)} jobs in {e(pl[2])}</h1>
<p class="lede">There are <strong>{len(x)}</strong> {e(name)} roles {'open to people in Australia' if pl[0] == 'Remote' else 'in ' + e(pl[3])} right now{e(employers_line(x))}. Updated {updated}.</p>
<p><a class="btn" href="{e(board_link(disc=name, code=pl[0]))}">Search and filter these roles</a></p>
{role_list(x)}""",
                 [{"@type": "CollectionPage", "name": f"{name} jobs in {pl[2]}", "url": f"{BASE}/jobs/{slug}/{pl[1]}/", "dateModified": today,
                   "mainEntity": item_list(x)}])

    # ---------- old category addresses ----------
    for old, new in MOVED.items():
        for sub in [""] + [pl[1] + "/" for pl in PLACES]:
            to = f"/jobs/{new}/" + (sub if any(s == new and pl[1] + "/" == sub for _, s, pl, _ in combos) else "")
            os.makedirs(f"jobs/{old}/{sub}", exist_ok=True)
            open(f"jobs/{old}/{sub}index.html", "w").write(
                f'<!DOCTYPE html><html lang="en-AU"><head><meta charset="utf-8"><title>This page has moved · DesignRoles AU</title>'
                f'<link rel="canonical" href="{e(BASE + to)}"><meta http-equiv="refresh" content="0; url={e(to)}"></head>'
                f'<body><p>This page has moved to <a href="{e(to)}">{e(to)}</a>.</p></body></html>')

    # ---------- /jobs/<location>/ ----------
    for code, slug, label, sentence in PLACES:
        rs = newest([j for j in jobs if _in_place(j, code)])
        place_counts[slug] = (label, len(rs))
        by_disc = Counter(j.get("discipline") for j in rs)
        disc_line = ", ".join(f"{k} ({v})" for k, v in by_disc.most_common() if k)
        where = "open to people in Australia" if code == "Remote" else f"in {sentence}"
        lede = (f"There are <strong>{len(rs)}</strong> design, research and content roles {e(where)} right now{e(employers_line(rs))}. "
                if rs else f"There are no design, research or content roles {e(where)} on the board today. New roles are added every morning. ")
        heading = "Remote design, research and content jobs" if code == "Remote" else f"Design, research and content jobs in {label}"
        page(f"jobs/{slug}", heading, f"{len(rs)} design, research and content jobs {where}, updated {updated}.",
             [("Home", "/"), ("Jobs", "/jobs/"), (label, f"/jobs/{slug}/")],
             f"""<h1>{e(heading)}</h1>
<p class="lede">{lede}Updated {updated}.</p>
{f'<p>By discipline: {e(disc_line)}.</p>' if disc_line else ''}
<p><a class="btn" href="{e(board_link(code=code))}">Search and filter these roles</a></p>
{role_list(rs)}""",
             [{"@type": "CollectionPage", "name": heading, "url": f"{BASE}/jobs/{slug}/", "dateModified": today, "mainEntity": item_list(rs)}],
             index=bool(rs))

    # ---------- /jobs/ ----------
    dl = "".join(f'<li><a href="/jobs/{s}/">{e(n)} jobs</a> ({c})</li>' for s, (n, c) in disc_counts.items())
    pl_ = "".join(f'<li><a href="/jobs/{s}/">{e(n)}</a> ({c})</li>' for s, (n, c) in place_counts.items())
    cl = "".join(f'<li><a href="/jobs/{s}/{p[1]}/">{e(n)} jobs in {e(p[2])}</a> ({c})</li>' for n, s, p, c in combos)
    page("jobs", "Design, research and content jobs in Australia", f"Browse {d['count']} design, research and content jobs in Australia by discipline and location, updated {updated}.",
         [("Home", "/"), ("Jobs", "/jobs/")],
         f"""<h1>Design, research and content jobs in Australia</h1>
<p class="lede"><strong>{d['count']}</strong> roles open right now, updated {updated}. Browse by discipline or location, or <a href="/">search the full board</a>.</p>
<h2>By discipline</h2><ul class="links">{dl}</ul>
<h2>By location</h2><ul class="links">{pl_}</ul>
{f'<h2>Popular searches</h2><ul class="links">{cl}</ul>' if cl else ''}
<p><a href="/roles/">Every live role, newest first</a></p>""",
         [{"@type": "CollectionPage", "name": "Design, research and content jobs in Australia", "url": f"{BASE}/jobs/", "dateModified": today}])

    # ---------- /roles/ (every live role) ----------
    allr = newest(jobs)
    page("roles", "All design, research and content roles", f"All {len(allr)} live design, research and content roles in Australia, newest first, updated {updated}.",
         [("Home", "/"), ("All roles", "/roles/")],
         f"""<h1>All live roles</h1>
<p class="lede"><strong>{len(allr)}</strong> design, research and content roles in Australia, newest first. Updated {updated}. <a href="/jobs/">Browse by discipline or location</a>.</p>
{role_list(allr)}""",
         [{"@type": "CollectionPage", "name": "All design, research and content roles", "url": f"{BASE}/roles/", "dateModified": today, "mainEntity": item_list(allr)}], section="roles")

    # ---------- /about/ with FAQ ----------
    faq = [
        ("What is DesignRoles AU?", "A free, independent job board for design, research and content roles in Australia. It covers UX, UI and product design, service design and CX, user research, content design, visual and brand design, design systems and design leadership."),
        ("Where do the roles come from?", "Every morning it checks about 300 employers' own careers sites, the WA, Queensland, South Australian, Northern Territory, Victorian and federal government job boards, and recruiter ads found through Adzuna. It keeps only roles that are genuinely design, research or content work."),
        ("How often is it updated?", f"Every morning, Perth time. The last update was {updated}, with {d['count']} live roles. Closed roles are removed automatically."),
        ("Is it free?", "Yes. There's no account and no sign-up. Saved roles are kept on your own device."),
        ("How do I apply?", "Each role links to the original ad, usually on the employer's own careers site. Always apply there."),
        ("Does it include remote roles?", "Yes, remote roles that are open to people living in Australia are included, and you can filter for them."),
        ("Does it show pay?", "Where the ad shows pay, the board shows it, and you can filter to roles that list pay. It never guesses salaries."),
    ]
    page("about", "About DesignRoles AU", "A free, independent board of design, research and content jobs in Australia, updated every morning from about 300 employers' own careers sites.",
         [("Home", "/"), ("About", "/about/")],
         f"""<h1>About DesignRoles AU</h1>
<p class="lede">Design roles are scattered. Plenty never reach the big job boards: they sit on a bank's careers site, a government portal or a university's hiring system. DesignRoles AU checks those sites every morning and puts the design, research and content roles in one place.</p>
<p><a class="btn" href="/">Browse {d['count']} live roles</a></p>
<h2>Questions</h2>
<dl class="faq">{"".join(f"<dt>{e(q)}</dt><dd>{e(a)}</dd>" for q, a in faq)}</dl>
<p><a href="/jobs/">Browse jobs by discipline or location</a></p>""",
         [{"@type": "AboutPage", "name": "About DesignRoles AU", "url": f"{BASE}/about/"},
          {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}], section="about")

    # ---------- links for the board's footer, readable without JavaScript ----------
    fd = " · ".join(f'<a href="/jobs/{s}/">{e(n)}</a>' for s, (n, c) in disc_counts.items() if c)
    fp = " · ".join(f'<a href="/jobs/{s}/">{e(n)}</a>' for s, (n, c) in place_counts.items() if c)
    footer = (f'<nav class="browse" aria-label="Browse jobs"><p>{d["count"]} design, research and content roles in Australia, updated {updated}. '
              f'<a href="/about/">About DesignRoles AU</a> · <a href="/roles/">All roles</a> · <a href="/jobs/">Browse by discipline or location</a></p>'
              + (f"<p>By discipline: {fd}</p>" if fd else "") + (f"<p>By location: {fp}</p>" if fp else "") + "</nav>")
    return urls, footer
