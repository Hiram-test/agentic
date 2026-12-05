#!/usr/bin/env bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
portable="$root/portable"
archive="$portable/runtime.tar.gz"
shopt -s nullglob
parts=("$archive".part[0-9][0-9][0-9])

if [[ -f "$archive" || ${#parts[@]} -gt 0 ]]; then
    read -r expected archive_name < "$portable/runtime.sha256"
    if [[ ! $expected =~ ^[0-9a-f]{64}$ || $archive_name != runtime.tar.gz ]]; then
        echo "Invalid runtime.sha256 in $portable" >&2
        exit 1
    fi
    cache_parent="$portable"
    if [[ ! -w "$cache_parent" ]]; then
        cache_parent="${XDG_CACHE_HOME:-${HOME:?Set HOME or XDG_CACHE_HOME}/.cache}/zjg-ccx"
        mkdir -p -- "$cache_parent"
    fi
    runtime="$cache_parent/.runtime-$expected"
    if [[ ! -x "$runtime/bin/python3.12" ]]; then
        tmp=$(mktemp -d -- "$cache_parent/.install-XXXXXXXX")
        trap 'rm -rf -- "$tmp"' EXIT
        mkdir -- "$tmp/payload"
        source_archive="$archive"
        if [[ ! -f "$source_archive" ]]; then
            source_archive="$tmp/runtime.tar.gz"
            cat -- "${parts[@]}" > "$source_archive"
        fi
        sum=$(sha256sum < "$source_archive")
        if [[ ${sum%% *} != "$expected" ]]; then
            echo "Incomplete or damaged portable runtime in $portable" >&2
            exit 1
        fi
        tar -xzf "$source_archive" -C "$tmp/payload"
        chmod u+x "$tmp/payload/bin/python3.12"
        if ! mv -T -- "$tmp/payload" "$runtime" 2>/dev/null && [[ ! -x "$runtime/bin/python3.12" ]]; then
            echo "Could not install the runtime in $runtime" >&2
            exit 1
        fi
        rm -rf -- "$tmp"
        trap - EXIT
    fi
    unset PYTHONPATH PYTHONUSERBASE
    export PYTHONHOME="$runtime" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
    export LD_LIBRARY_PATH="$runtime/ccx-libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    exec "$runtime/bin/python3.12" "$root/start.py" "$@"
fi

# A source-only checkout can use an existing Python and NumPy installation.
exec python3 "$root/start.py" "$@"
