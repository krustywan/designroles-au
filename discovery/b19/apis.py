import sys, json, urllib.request
UA={"Referer":"https://www.cbussuper.com.au/","User-Agent":"Mozilla/5.0 (compatible; DesignRolesAU/0.1)","Accept":"application/json"}
for u in sys.argv[1:]:
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20) as r:
            b=r.read(int(__import__("os").environ.get("N","3000"))).decode("utf8","ignore"); print("API",r.status,u,"|",b[:int(__import__("os").environ.get("N","300"))].replace("\n"," "))
    except Exception as e:
        print("API ERR",u,type(e).__name__,str(e)[:80])
