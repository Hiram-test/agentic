#!/usr/bin/env bash
set -euo pipefail
base_dir=$(cd -- "$(dirname -- "$0")" && pwd)
if [[ $# -ne 2 ]]; then
    echo "Usage: bash run.sh INPUT_DIRECTORY NEW_RUN_DIRECTORY" >&2
    exit 2
fi
input_dir=$(cd -- "$1" && pwd)
run_parent=$(cd -- "$(dirname -- "$2")" && pwd)
run_dir="$run_parent/$(basename -- "$2")"
[[ ! -e "$run_dir" ]] || { echo "Run directory already exists: $run_dir" >&2; exit 2; }

for input in manuscript.txt references/样式说明.md; do
    [[ -s "$input_dir/$input" ]] || { echo "Missing input: $input_dir/$input" >&2; exit 2; }
done
export FIGURE_PYTHON="${FIGURE_PYTHON:-python3}"
for command in "$FIGURE_PYTHON" codex soffice pdftoppm "${DSH_BIN:-dsh}"; do
    command -v "$command" >/dev/null || { echo "Missing executable: $command" >&2; exit 2; }
done
"$FIGURE_PYTHON" -c 'import PIL, pptx'
if [[ -n ${FIGURE_CODEX_HOME:-} ]]; then
    export FIGURE_CODEX_HOME="$(cd -- "$FIGURE_CODEX_HOME" && pwd)"
fi
mkdir -m 700 -- "$run_dir"
cp -R -- "$input_dir" "$run_dir/input"
cp -R -- "$base_dir/driver" "$run_dir/driver"
[[ -s "$run_dir/input/SKILL.md" ]] || cp -- "$base_dir/figure-design-skill.md" "$run_dir/input/SKILL.md"
printf 'Run directory: %s\n' "$run_dir"
cd -- "$run_dir"
export FIGURE_SCAN="${FIGURE_SCAN:-1}"
"${DSH_BIN:-dsh}" headless --patch "$run_dir/driver/agent.patch.yml" \
    '按图件要求、Skill 和样图完成主图，再独立复验。' > dsh.out 2> dsh.stderr
cat result.json
