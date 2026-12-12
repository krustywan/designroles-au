import sys; sys.path.insert(0,".")
import connectors as C
C.candidate=lambda t: True
for loc in ["en_US","en_GB"]:
    try: js=list(C.sf_rss("careers.bendigobank.com.au","Bendigo and Adelaide Bank",loc)); print("BB",loc,len(js),[j["title"][:30] for j in js][:3])
    except Exception as e: print("BB",loc,"ERR",repr(e)[:100])
