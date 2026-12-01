import json, os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'driver'))
from codex_session import codex_turn
grant=json.loads((Path(os.environ['DSH_HOME'])/'.credentials.yaml').read_text())['records']['llm-pi-ai/openai-codex']['payload']
codex_turn('baseline_reviewer',0,'''单次独立原稿图审阅。读 input/user-task.txt 的最新用户补充，实际打开 input/original.png 和参照库的 Segment Anything 图1，读 input/SKILL.md、样式说明和原文相关段落。按补充规定的八个维度生成逐项等宽对照报告 baseline/review.md。先解释布局丰满度和合理性等视觉差距，再评箭头逻辑和内容。有可测量的尺寸或相对占比可以给出。只提供审查报告，不改任何图，当前版本必须是 input/original.png。''',grant)
