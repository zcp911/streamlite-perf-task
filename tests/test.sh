#!/bin/bash
set -euo pipefail
export SE_REPO="${SE_REPO:-/app/repo}"
cd /tests
exec python3 -I -m pytest -q /tests/test_hidden.py -p no:cacheprovider
