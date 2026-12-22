#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
tectonic -Z "search-path=$PWD/../model/report" \
    -Z "search-path=${2:-$PWD/src}" \
    -Z "search-path=$PWD/src" -o build "src/pdf/${1:-report}.tex"
