#!/usr/bin/env bash
set +e
mkdir -p discovery/out
python discovery/b19/deeplink.py 2>&1 | grep -E "SR|DEEPLINK|Error" | cut -c1-600
python discovery/test_sources.py discovery/b19/new_sources.json 2>&1 | grep -E '^TEST|^TOTAL|REJECT' | cut -c1-160 | head -80
exit 0
