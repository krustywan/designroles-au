import json, urllib.request, sys
sys.path.insert(0, ".")
import tagger as T
d = json.load(urllib.request.urlopen("https://designroles.au/jobs.json", timeout=30))
for j in d["jobs"]:
    if T.discipline(j["title"], j.get("summary", "")) is None:
        print("DROP", j["employer"][:30], "|", j["title"][:70], "|", j["source"])
print("APSLINKS", sum(1 for j in d["jobs"] if j["url"].endswith("/s/job-search")), "of", sum(1 for j in d["jobs"] if j["source"] == "aps-gazette"))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto("https://www.apsjobs.gov.au/s/job-search", wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(12000)
    hrefs = pg.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
    print("APSHREFS", [h for h in dict.fromkeys(hrefs) if "job" in h.lower()][:10])
    for u in ("https://www.apsjobs.gov.au/s/job-search?searchString=Community%20Customer%20Experience",
              "https://www.apsjobs.gov.au/s/job-search?keyword=Community%20Customer%20Experience"):
        pg.goto(u, wait_until="domcontentloaded", timeout=60000); pg.wait_for_timeout(12000)
        t = pg.inner_text("body")
        print("APSQ", u[-45:], "| mentions title:", "Community & Customer Experience" in t, "| len", len(t), "|", " ".join(t.split())[:300])
    b.close()
