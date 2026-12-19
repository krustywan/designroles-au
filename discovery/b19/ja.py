import urllib.request, re
KEYS = {"Cbus": ("au1_kcycakpxi2yubhvgqiabb7ylry", "https://www.cbussuper.com.au/"),
        "ubank": ("AU5_lupbc3cbigbuvhwkwwanoak7uu", "https://www.ubank.com.au/"),
        "Curtin": ("AU6_klpob7rbkadenmkicx2r7fya7a", "https://staff.curtin.edu.au/")}
for name, (key, ref) in KEYS.items():
    for q in (f"callback=cb&key={key}&jobsPerPage=100&showHeader=false", f"key={key}&jobsPerPage=100&callback=jQuery1_2&_=1"):
        u = "https://apps.jobadder.com/widgets/V1/Jobs/RenderJobList?" + q
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Referer": ref}), timeout=20)
            b = r.read().decode("utf8", "ignore")
            links = re.findall(r'href=\\\\?"([^"\\\\]+)', b)
            print("JA", name, r.status, len(b), "| links:", links[:4], "| head:", b[:900].replace("\n", " "))
            break
        except Exception as e:
            print("JA ERR", name, q[:30], e)
