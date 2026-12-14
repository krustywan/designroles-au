"""Probe: find logos for employers that had none on the board; prints images as base64 so they can be read from the log."""
import base64, json, re, sys, urllib.parse, urllib.request
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
WUA = "DesignRolesAU-logo-check/1.0 (https://github.com/krustywan/designroles-au)"
def get(url, n=3_000_000):
    ua = WUA if "wiki" in url else UA
    r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=30)
    return r.headers.get("content-type", ""), r.read(n), r.geturl()
def show(url):
    try:
        ct, b, final = get(url)
    except Exception as e:
        print("ERR", url, e); return
    img = ct.startswith("image") or b[:4] in (b"\x89PNG", b"<svg") or b[:3] == b"\xff\xd8\xff"
    print("GOT", url, "->", final, ct, len(b))
    if img and len(b) < 400_000:
        print("B64", url, base64.b64encode(b).decode())
    return ct, b
# 1. which jobs had no logo
try:
    _, b, _ = get("https://krustywan.github.io/designroles-au/jobs.json")
    for j in json.loads(b)["jobs"]:
        if j["employer"] in sys.argv[1].split("|"):
            print("JOB", json.dumps({k: j.get(k) for k in ("employer", "title", "url", "source", "location")}))
except Exception as e:
    print("ERR jobs", e)
# 2. logos
for item in sys.argv[2:]:
    name, dom = item.split("=")
    print("=====", name, dom)
    for u in (f"https://www.{dom}/apple-touch-icon.png", f"https://{dom}/apple-touch-icon.png",
              f"https://www.google.com/s2/favicons?domain={dom}&sz=256"):
        show(u)
    for home in (f"https://www.{dom}/", f"https://{dom}/"):
        try:
            ct, b, final = get(home)
        except Exception as e:
            print("ERR", home, e); continue
        html = b.decode("utf-8", "ignore")
        print("HOME", home, final, len(html))
        cands = re.findall(r'<link[^>]+rel="[^"]*(?:icon|apple-touch)[^"]*"[^>]*>', html, re.I)
        cands += [t for t in re.findall(r'<img[^>]+>', html, re.I) if "logo" in t.lower()][:4]
        for t in cands[:10]:
            print("TAG", t[:300])
            m = re.search(r'(?:href|src)="([^"]+)"', t)
            if m:
                show(urllib.parse.urljoin(final, m.group(1).replace("&amp;", "&")))
        for m in re.finditer(r'logo', html, re.I):
            print("SNIP", re.sub(r"\s+", " ", html[max(0, m.start()-200):m.start()+300]))
            break
        for m in re.findall(r'(?:src|href)="([^"]+\.(?:svg|png)[^"]*)"', html)[:15]:
            print("ASSET", m)
        break
    try:
        api = "https://www.wikidata.org/w/api.php?format=json&"
        hits = json.loads(get(api + urllib.parse.urlencode({"action": "wbsearchentities", "search": name, "language": "en", "limit": 3}))[1])["search"]
        for h in hits:
            ent = json.loads(get(api + urllib.parse.urlencode({"action": "wbgetentities", "ids": h["id"], "props": "claims"}))[1])["entities"][h["id"]]["claims"]
            sites = [c["mainsnak"].get("datavalue", {}).get("value") for c in ent.get("P856", [])]
            logos = [c["mainsnak"].get("datavalue", {}).get("value") for c in ent.get("P154", [])]
            print("WD", h["id"], h.get("label"), h.get("description"), sites, logos)
            if logos:
                for lg in logos:
                    show("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(lg.replace(" ", "_")) + "?width=512")
    except Exception as e:
        print("ERR wikidata", e)
# 3. adzuna ads: who is the employer?
for u in ["https://www.adzuna.com.au/details/6002246544", "https://www.adzuna.com.au/details/6002244606"]:
    try:
        _, b, final = get(u)
        h = b.decode("utf-8", "ignore")
        print("ADZ", u, final, len(h))
        for kw in ("Begun", "K1 Industries", "K1"):
            for m in list(re.finditer(kw, h))[:3]:
                print("ADZSNIP", kw, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h[max(0, m.start()-300):m.start()+400])))
        print("ADZLINKS", sorted(set(re.findall(r'https?://(?:www\.)?([a-z0-9.-]+)', h)))[:60])
    except Exception as e:
        print("ERR", u, e)
