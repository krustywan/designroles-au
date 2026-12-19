#!/usr/bin/env bash
set +e
pip install -q playwright >/dev/null 2>&1 && python -m playwright install --with-deps chromium >/dev/null 2>&1
python discovery/newcheck.py 2>&1 | cut -c1-900
exit 0
