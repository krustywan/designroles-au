import json, urllib.request, collections, datetime
d = json.load(urllib.request.urlopen("https://krustywan.github.io/designroles-au/jobs.json"))
J = d["jobs"]; print("GEN", d["generated"], len(J))
print("FS", collections.Counter(j.get("first_seen") for j in J).most_common(10))
print("POSTED", collections.Counter((j.get("posted") or "")[:7] for j in J).most_common(10))
today = datetime.date.fromisoformat(d["generated"][:10])
def days(s):
    try: return (today - datetime.date.fromisoformat((s or "")[:10])).days
    except Exception: return None
new = [j for j in J if (days(j.get("first_seen")) is not None and days(j.get("first_seen")) <= 7) or (days(j.get("posted")) is not None and days(j.get("posted")) <= 7)]
print("ISNEW", len(new))
for j in J[:4] + J[-8:]:
    print("ROW", j["employer"][:22], "| posted", j.get("posted"), "| first_seen", repr(j.get("first_seen")))

def new2(j):
    b = days(j.get("posted"))
    if b is not None: return b <= 7
    a = days(j.get("first_seen")); return a is not None and a <= 7
print("NEWRULE", sum(map(new2, J)), "of", len(J))
