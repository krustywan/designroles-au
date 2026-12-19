#!/usr/bin/env bash
set +e
python discovery/newcheck.py 2>&1 | cut -c1-400
exit 0
