#!/usr/bin/env bash
# Batch probe (Dec 12): which hiring platform each employer uses. Compact output only.
python3 discovery/probe.py discovery/batch_dec12.csv | python3 -c "
import sys,json
for l in sys.stdin:
    if not l.startswith('PROBE '): continue
    r=json.loads(l[6:]); f={k:v['match'][:90] for k,v in r['found'].items()}
    print('P',r['name'],'|',f or '-','| ok',len(r['ok']),'| blocked',r['blocked'][:2])
"
python3 discovery/probe3.py discovery/guesses_dec12.json | grep -v '| -$' || true
