import re, urllib.request
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"}
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read().decode("utf-8","replace")
    except Exception as e: return f"ERR {e}"
for u in ["https://www.vml.com/careers/job/8945773002-au-lead-experience-strategist?gh_jid=8945773002",
          "https://boards.greenhouse.io/embed/job_app?token=8945773002"]:
    h=get(u); print("==", u, len(h), h[:120].replace("\n"," "))
    for m in sorted(set(re.findall(r'greenhouse[^"\'\s<>]{0,120}', h)))[:40]: print("  ", m)
    for m in sorted(set(re.findall(r'(?:board_token|boardToken|for=)["\':=\s]*[a-z0-9_-]{3,40}', h, re.I)))[:20]: print("  tok", m)
