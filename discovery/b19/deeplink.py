from playwright.sync_api import sync_playwright
import urllib.request, json
print("SR", urllib.request.urlopen("https://api.smartrecruiters.com/v1/companies/HEALTHENGINE1/postings?limit=5").read()[:300])
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto("https://www.ubank.com.au/why-ubank/join-our-team?ja-job=942581", wait_until="domcontentloaded", timeout=40000)
    pg.wait_for_timeout(8000)
    t = pg.inner_text("body")
    print("DEEPLINK ubank", "Studio Operations Lead" in t, "Apply" in t, t[t.find("Studio Operations"):][:300].replace("\n", " | "))
    b.close()
