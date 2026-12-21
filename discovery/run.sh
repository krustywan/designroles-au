#!/usr/bin/env bash
# Probe: check candidate employer websites and whether their logos fetch
for d in akcelo.com akcelo.co begun.com neara.com k1industries.com; do
  echo "SITE $d: $(curl -sL -o /tmp/h.html -w '%{http_code} %{url_effective}' -A 'Mozilla/5.0' https://$d/) TITLE: $(grep -oiE '<title[^>]*>[^<]*' /tmp/h.html | head -1)"
done
mkdir -p logos
python - <<'PY'
import fetch_logos, os
for d in ["akcelo.com","akcelo.co","begun.com","neara.com"]:
    try: print("LOGO", d, fetch_logos.one((d, d)))
    except Exception as e: print("LOGO", d, "error", e)
print("FILES", os.listdir("logos"))
PY
