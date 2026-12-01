#!/usr/bin/env bash
# Probe: is careers.safewill.com a Teamtailor site, and what's its domain/logo?
mkdir -p discovery/out
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
curl -sSL -A "$UA" -D discovery/out/page.headers -o discovery/out/page.html https://careers.safewill.com/jobs/8724101-lead-product-designer || true
curl -sSL -A "$UA" -o discovery/out/jobs.rss https://careers.safewill.com/jobs.rss || true
curl -sSL -A "$UA" -o discovery/out/home.html https://safewill.com/ || true
head -c 600 discovery/out/page.headers; echo
grep -o -i 'teamtailor[^"]\{0,60\}' discovery/out/page.html | head -5
echo "RSS items: $(grep -c '<item>' discovery/out/jobs.rss)"
grep -o '<title>[^<]*</title>' discovery/out/jobs.rss | head -20
python3 -c "
import connectors as C
for j in C.teamtailor('careers.safewill.com','Safewill'): print('JOB', j['title'], '|', j['location'], '|', j['url'])
"
grep -o -i '<link[^>]*icon[^>]*>' discovery/out/home.html | head
grep -o -i '<meta[^>]*og:image[^>]*>' discovery/out/home.html discovery/out/page.html | head
