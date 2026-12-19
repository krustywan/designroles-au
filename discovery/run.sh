#!/usr/bin/env bash
# What the testing-only Probe workflow runs on probe/* branches.
set +e
mkdir -p discovery/out
python discovery/b19/browser.py discovery/b19/batch.csv 2>&1 | grep -E '^BROWSER|Error' | tee discovery/out/browser.txt
python discovery/probe3.py discovery/b19/guesses.json 2>&1 | grep '^GUESS' | grep -v '| -$' | tee discovery/out/guess.txt
python discovery/probe.py discovery/b19/batch.csv 2>&1 | grep '^PROBE' | python3 -c "
import sys,json
for l in sys.stdin:
    d=json.loads(l[6:]); print('PROBE', d['name'], '|', {k:v['match'][:90] for k,v in d['found'].items()}, '| blocked:', d['blocked'][:1])
" | tee discovery/out/probe.txt
exit 0
