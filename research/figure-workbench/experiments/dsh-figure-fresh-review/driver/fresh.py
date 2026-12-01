from pathlib import Path
import hashlib
import json
import os
from codex_session import WORKSPACE, codex_turn
job=WORKSPACE
image=job/'input/candidate.png'
deck=job/'input/candidate.pptx'
before=[hashlib.sha256(p.read_bytes()).digest() for p in (image,deck)]
grant=json.loads((Path(os.environ['DSH_HOME'])/'.credentials.yaml').read_text())['records']['llm-pi-ai/openai-codex']['payload']
prompt='''只执行一次独立审阅。首先读 input/user-task.txt 的用户要求（本次仅执行审阅，不执行改图与循环）、input/SKILL.md 和 input/references/样式说明.md。实际打开待审成图 input/candidate.png、库内 Segment Anything 图1（主参照）和至少另一张适用的真实参照。工程依据读 input/manuscript.txt，必要时查 input/manuscript.docx 和 input/candidate.pptx。按约150 mm等宽检查。严格先布局（丰满度、组织、边距）、再样式（颜色、框、字体）、最后内容和箭头；每项写两张图上的具体依据、差距和单项判定，最后给整图交付判定。把独立原始审阅保存到 review.md。原稿、图及样图只读，不修改、不制图、不委托。'''
codex_turn('reviewer',1,prompt,grant)
assert (job/'review.md').stat().st_size>0
assert before==[hashlib.sha256(p.read_bytes()).digest() for p in (image,deck)]
print('Review saved to review.md', flush=True)
