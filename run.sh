#!/bin/sh
set -eu
CDPATH= cd -- "$(dirname -- "$0")"
if [ "$#" -eq 0 ]; then
    set -- gui
fi
exec python3 ./run.py "$@"
