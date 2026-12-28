#!/usr/bin/env bash
set -euo pipefail
SOL_DIR="${SOLUTION_DIR:-/solution}"
REPO="${SE_REPO:-/app/repo}"
cd "$REPO"
git apply --whitespace=nowarn "$SOL_DIR/patch.diff"
echo "reference solution applied"
