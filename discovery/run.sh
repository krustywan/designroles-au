#!/usr/bin/env bash
set +e
mkdir -p discovery/out
python discovery/b19/ja.py 2>&1 | cut -c1-1500
python discovery/b19/browser.py discovery/b19/batch4.csv 2>&1 | grep -E '^BROWSER' | cut -c1-2500
python discovery/test_sources.py discovery/b19/new_sources.json 2>&1 | grep -E '^TEST|^TOTAL|REJECT' | cut -c1-160 | head -60
python3 -c "
import sys; sys.path.insert(0,'.'); import connectors as C
b=C.get('https://employmenthero.com/jobs/organisations/hotdoc-tx0mi/').decode('utf8','ignore')
import re; L=sorted(set(re.findall(r'/jobs/position/[\w-]+/',b))); print('EHLINKS',len(L),L[:5])
if L:
  p=C.get('https://employmenthero.com'+L[0]).decode('utf8','ignore'); print('EHLD', 'JobPosting' in p, C.jsonld_job(p) and {k:str(v)[:80] for k,v in C.jsonld_job(p).items()})
" 2>&1 | cut -c1-1500
exit 0
