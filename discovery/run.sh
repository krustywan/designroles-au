#!/usr/bin/env bash
set +e
mkdir -p discovery/out
python discovery/b19/apis.py "https://api.gem.com/job_board/v0/linktree/job_posts/" "https://meu.careers.hibob.com/api/job-ad" "https://boards-api.greenhouse.io/v1/boards/spaceship/jobs" "https://apply.workable.com/api/v1/widget/accounts/mathspace" "https://api.ashbyhq.com/posting-api/job-board/liquid" 2>&1 | tee discovery/out/api.txt
python discovery/b19/browser.py discovery/b19/batch2.csv 2>&1 | grep -E '^BROWSER' | tee discovery/out/browser.txt
python discovery/test_sources.py discovery/b19/new_sources.json 2>&1 | grep -E '^TEST|^TOTAL|REJECT' | cut -c1-140 | head -150 | tee discovery/out/test.txt
exit 0
