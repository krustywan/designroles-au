#!/usr/bin/env bash
# Probe: print today's board entries for employers missing a logo
curl -sIL https://krustywan.github.io/designroles-au/jobs.json | grep -iE "^(HTTP|location)"
curl -sIL https://krustywan.github.io/designroles-au/ | grep -iE "^(HTTP|location)"
curl -sL https://krustywan.github.io/designroles-au/jobs.json -o /tmp/j.json
python - <<'PY'
import json
for x in json.load(open('/tmp/j.json'))['jobs']:
    if x['employer'] in ['Akcelo','Begun','K1 Industries','Neara']:
        print('JOB', x['employer'], '|', x.get('source'), '|', x.get('url'), '|', x.get('title'), '|', (x.get('description') or '')[:400].replace('\n',' '))
PY
