#!/usr/bin/env bash
set -euo pipefail
seed_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
input_dir="${1:-$seed_dir/input}"
scratch_dir="$(dirname "$seed_dir")"
run_dir="$(mktemp -d "$scratch_dir/dsh-general-architecture.XXXXXX")"
mkdir -p "$run_dir/driver"
cp -R -- "$input_dir" "$run_dir/input"
if [[ $# -eq 0 ]]; then
    cp -- /workspace/.agents/skills/academic-figure-design/SKILL.md "$run_dir/input/SKILL.md"
    reference_library="/workspace/library-files/AI会议论文主图参照库 v1"
    cp -- "$reference_library/样式说明.md" "$run_dir/input/references/"
    cp -R -- "$reference_library/论文画法与配色" "$run_dir/input/references/"
fi
cp -- "$seed_dir/driver/run.py" "$seed_dir/driver/visual_review.py" "$seed_dir/driver/style_workflow.py" "$seed_dir/driver/plan.py" "$seed_dir/driver/tool.mjs" "$seed_dir/driver/agent.patch.yml" "$run_dir/driver/"
printf 'Run directory: %s\n' "$run_dir"
if [[ -z "${DSH_HOME:-}" ]]; then
    DSH_HOME="$(cat /tmp/dsh-device-home)"
fi
export DSH_HOME
export NODE_USE_ENV_PROXY=1
cd -- "$run_dir"
FIGURE_SCAN=1 timeout 720 /workspace/deepseek-harness/node_modules/.bin/dsh headless --patch "$run_dir/driver/agent.patch.yml" '从原文自动重做图1，表达通用架构。' > "$run_dir/dsh.out" 2> "$run_dir/dsh.stderr"
cat -- "$run_dir/result.json"
