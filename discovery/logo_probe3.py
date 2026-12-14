"""Probe 3: logo sources for Teachers Health (CSS / sprite), CSIRO and NAB (sites block GitHub)."""
import base64, json, re, urllib.parse, urllib.request
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
WUA = "DesignRolesAU-logo-check/1.0 (https://github.com/krustywan/designroles-au)"
def get(url):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": WUA if "wiki" in url else UA}), timeout=30)
    return r.headers.get("content-type", ""), r.read(3_000_000), r.geturl()
def show(url):
    try:
        ct, b, final = get(url)
    except Exception as e:
        print("ERR", url, e); return None
    print("GOT", url, "->", final, ct, len(b))
    if (ct.startswith("image") or b[:4] in (b"\x89PNG", b"<svg", b"<?xm")) and len(b) < 400_000:
        print("B64", url, base64.b64encode(b).decode())
    return b
# Teachers Health: find the CSS that styles .master-logo
_, b, _ = get("https://www.teachershealth.com.au/")
html = b.decode("utf-8", "ignore")
for css in re.findall(r'<link[^>]+href="([^"]+\.css[^"]*)"', html)[:6]:
    u = urllib.parse.urljoin("https://www.teachershealth.com.au/", css.replace("&amp;", "&"))
    try:
        c = get(u)[1].decode("utf-8", "ignore")
    except Exception as e:
        print("ERR", u, e); continue
    print("CSS", u, len(c))
    for m in re.finditer(r'master-logo[^{]*\{[^}]*\}', c):
        print("RULE", m.group(0)[:500])
        for im in re.findall(r'url\(["\']?([^"\')]+)', m.group(0)):
            if not im.startswith("data:"):
                show(urllib.parse.urljoin(u, im))
for m in re.findall(r'(?:og:image|twitter:image)"[^>]*content="([^"]+)"', html):
    print("OG", m); show(urllib.parse.urljoin("https://www.teachershealth.com.au/", m))
sp = show("https://www.teachershealth.com.au/static/svg/v-639304381160000000/sprite.svg")
if sp:
    print("SPRITEIDS", re.findall(rb'id="([^"]+)"', sp)[:80])
# CSIRO and NAB: other places their own icons live
for u in ["https://icons.duckduckgo.com/ip3/csiro.au.ico", "https://icons.duckduckgo.com/ip3/www.csiro.au.ico", "https://research.csiro.au/apple-touch-icon.png",
          "https://research.csiro.au/", "https://data.csiro.au/", "https://www.google.com/s2/favicons?domain=www.csiro.au&sz=256",
          "https://www.google.com/s2/favicons?domain=research.csiro.au&sz=256",
          "https://icons.duckduckgo.com/ip3/nab.com.au.ico", "https://icons.duckduckgo.com/ip3/www.nab.com.au.ico",
          "https://www.google.com/s2/favicons?domain=www.nab.com.au&sz=256", "https://news.nab.com.au/", "https://news.nab.com.au/apple-touch-icon.png"]:
    b = show(u)
    if b and b[:200].lower().find(b"<html") >= 0 or (b and b"<!doctype" in b[:200].lower()):
        h = b.decode("utf-8", "ignore")
        for t in (re.findall(r'<link[^>]+rel="[^"]*(?:icon|apple-touch)[^"]*"[^>]*>', h, re.I) + [t for t in re.findall(r'<img[^>]+>', h, re.I) if "logo" in t.lower()])[:8]:
            print("TAG", t[:300])
            m = re.search(r'(?:href|src)="([^"]+)"', t)
            if m:
                show(urllib.parse.urljoin(u, m.group(1).replace("&amp;", "&")))
# Wikimedia Commons file search
for q in ["CSIRO logo", "National Australia Bank logo", "NAB logo"]:
    try:
        r = json.loads(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q, "srnamespace": 6, "srlimit": 6, "format": "json"}))[2] and get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q, "srnamespace": 6, "srlimit": 6, "format": "json"}))[1])
        titles = [h["title"] for h in r["query"]["search"]]
        print("COMMONS", q, titles)
        for t in titles[:3]:
            show("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(t.removeprefix("File:").replace(" ", "_")) + "?width=512")
    except Exception as e:
        print("ERR commons", q, e)
