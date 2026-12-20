#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
py="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
if [ ! -x "$py" ]; then py=python3; fi
export PATH="$PWD/view/tooling/.deps:$PATH"
exec "${PYTHON:-$py}" -B view/tooling/build.py "$@"
