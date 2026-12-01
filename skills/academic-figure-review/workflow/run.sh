#!/usr/bin/env bash
set -euo pipefail
base_dir=$(cd -- "$(dirname -- "$0")" && pwd)
if [[ ${1:-} == --resume && $# -eq 2 ]]; then
    run_dir=$(cd -- "$2" && pwd)
    [[ -f "$run_dir/driver/run.py" && -f "$run_dir/.run.lock" ]] || {
        echo "Not a resumable figure run: $run_dir" >&2
        exit 2
    }
    export FIGURE_RESUME=1
elif [[ $# -eq 2 && ${1:-} != --resume ]]; then
    input_dir=$(cd -- "$1" && pwd)
    run_parent=$(cd -- "$(dirname -- "$2")" && pwd)
    run_dir="$run_parent/$(basename -- "$2")"
    for input in manuscript.txt references/样式说明.md; do
        [[ -s "$input_dir/$input" ]] || { echo "Missing input: $input_dir/$input" >&2; exit 2; }
    done
    export FIGURE_RESUME=0
else
    echo "Usage: bash run.sh INPUT_DIRECTORY NEW_RUN_DIRECTORY" >&2
    echo "       bash run.sh --resume RUN_DIRECTORY" >&2
    exit 2
fi
export FIGURE_PYTHON="${FIGURE_PYTHON:-python3}"
for command in "$FIGURE_PYTHON" codex soffice pdftoppm flock "${DSH_BIN:-dsh}"; do
    command -v "$command" >/dev/null || { echo "Missing executable: $command" >&2; exit 2; }
done
"$FIGURE_PYTHON" -c 'import PIL, pptx'
if [[ -n ${FIGURE_CODEX_HOME:-} ]]; then
    export FIGURE_CODEX_HOME="$(cd -- "$FIGURE_CODEX_HOME" && pwd)"
fi
if [[ -n ${DSH_HOME:-} ]]; then
    export DSH_HOME="$(cd -- "$DSH_HOME" && pwd)"
fi
if [[ -n ${FIGURE_REFERENCE_LIBRARY:-} ]]; then
    export FIGURE_REFERENCE_LIBRARY="$(cd -- "$FIGURE_REFERENCE_LIBRARY" && pwd)"
fi
if [[ "$FIGURE_RESUME" == 0 ]]; then
    mkdir -m 700 -- "$run_dir"
    cp -R -- "$input_dir" "$run_dir/input"
    cp -R -- "$base_dir/driver" "$run_dir/driver"
    [[ -s "$run_dir/input/SKILL.md" ]] || cp -- "$base_dir/figure-design-skill.md" "$run_dir/input/SKILL.md"
    touch "$run_dir/.run.lock"
fi
printf 'Run directory: %s\n' "$run_dir"
cd -- "$run_dir"
export FIGURE_SCAN="${FIGURE_SCAN:-1}"
flock --exclusive --nonblock --conflict-exit-code 75 --close "$run_dir/.run.lock" \
    "${DSH_BIN:-dsh}" headless --patch "$run_dir/driver/agent.patch.yml" \
    '按图件要求、Skill 和样图完成主图，再独立复验。' >> dsh.out 2>> dsh.stderr
cat result.json
