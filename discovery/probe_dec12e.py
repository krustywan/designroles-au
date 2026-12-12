import sys; sys.path.insert(0,".")
import connectors as C
C.candidate=lambda t: True
for co in ["bendigoand","bendigoandP","bendigo"]:
    try: js=list(C.sf_classic("career10.successfactors.com",co,"B")); print("BB",co,len(js),[j["title"][:30] for j in js][:3])
    except Exception as e: print("BB",co,"ERR",repr(e)[:100])
