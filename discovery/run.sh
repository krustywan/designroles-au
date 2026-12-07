#!/usr/bin/env bash
# Probe: try fetching logos for employers that had none on the board.
set -e
mkdir -p discovery/out/logos
cd discovery/out
cp ../../fetch_logos.py .
python -c "
import fetch_logos as F
for it in [('Myer','myer.com.au'),('Harvey Norman','harveynorman.com.au'),('Australian National University','anu.edu.au')]: print(F.one(it))
"
for u in https://www.myer.com.au/ https://www.harveynorman.com.au/ https://www.anu.edu.au/; do curl -sL -m 30 -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36' -o "home_$(echo $u | cut -d/ -f3).html" -w "%{http_code} $u\n" "$u" || true; done
ls -la logos
