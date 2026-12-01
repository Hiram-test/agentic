#!/usr/bin/env bash
set -euo pipefail

archive=$(cd -- "$(dirname -- "$0")" && pwd)
repository=$(cd -- "$archive/../.." && pwd)
fixture="$archive/experiments/figure-compact-layout-smoke"
run=$(mktemp -d "${TMPDIR:-/tmp}/figure-archive-smoke.XXXXXX")

cp -R "$repository/skills/academic-figure-review/workflow/driver" "$run/"
cp -R "$fixture/checked/input" "$run/"
mkdir -p "$run/input/references/framework"
while IFS= read -r reference; do
    [[ $reference == framework/* ]] || continue
    cp "$fixture/checked/draft-00/figure.png" "$run/input/references/$reference"
done < "$run/input/references/selected.txt"

cd -- "$run"
PATH="$fixture/bin:$PATH" FIGURE_CODEX_AUTH=codex FIGURE_SCAN=1 \
    FIGURE_TEST_DRAW="$fixture/checked/draft-00/draw.py" FIGURE_MAX_REVISIONS=1 \
    python3 driver/run.py
python3 - <<'PY'
import json
from pathlib import Path

result = json.loads(Path('result.json').read_text())
assert result['accepted'] is True and result['version'] == 'draft-01', result
print(Path.cwd() / 'final')
PY
