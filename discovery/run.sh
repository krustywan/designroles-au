#!/usr/bin/env bash
set +e
mkdir -p discovery/out
python3 -c "
import json,urllib.request
d=json.load(urllib.request.urlopen('https://api.gem.com/job_board/v0/linktree/job_posts/'))
print('GEMKEYS', len(d), sorted(d[0].keys()), {k:d[0][k] for k in d[0] if k!='content'})" 2>&1 | cut -c1-900
N=2500 python discovery/b19/apis.py "https://apps.jobadder.com/widgets/V1/Jobs/RenderJobList?key=au1_kcycakpxi2yubhvgqiabb7ylry&jobsPerPage=50" 2>&1
python discovery/b19/browser.py discovery/b19/batch3.csv 2>&1 | grep -E '^BROWSER' | tee discovery/out/browser.txt
python discovery/test_sources.py discovery/b19/new_sources.json 2>&1 | grep -E '^TEST|^TOTAL|REJECT' | cut -c1-140 | head -60
exit 0
