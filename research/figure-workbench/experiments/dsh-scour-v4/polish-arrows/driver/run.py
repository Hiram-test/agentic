import json
import shutil
from workflow_run import ROOT, INPUT, REFS, SKILL, TEXT, STYLE_STANCE, build, note, session, write_json

before = ROOT/'before'
version = ROOT/'refined'
version.mkdir()
shutil.copyfile(before/'draw.py', version/'draw.py')
material = f'\n【正文】\n{TEXT}\n【图件要求】\n{(INPUT/"figure-brief.txt").read_text()}\n【作图 Skill】\n{SKILL}'
audit = json.loads((before/'visual-review.json').read_text())
with session(version, developer_instructions=STYLE_STANCE) as turn:
    turn('revise',
         '继续精修第一张图，第二张是同一 V4 主样图，其余是辅助实图。按更新的 Skill 先审整图再改一次。'
         '用户指出最主要的问题是流程箭头用了太多不同颜色。保持现有构图、图示和模块的颜色，只优先统一所有主线、串行、并行、汇合、分流和反馈流程箭头的笔色。用虚线、线重和外围走线区别反馈，并校对箭尖颜色。又长又可由短标签替代的解释可压缩，细节保存在 caption.txt。保留主要技术关系和三路对应图示的对齐。'
         '实际编辑本目录 draw.py，生成可编辑源件，写短记录。当前图复验：'
         + json.dumps({key: audit[key] for key in ('text_economy', 'inside_alignment', 'color')}, ensure_ascii=False)
         + material, [before/'figure.png',*REFS])
build(version)
audit_dir = ROOT/'audit'
audit_dir.mkdir()
with session(audit_dir, developer_instructions=STYLE_STANCE) as turn:
    turn('review', '第一张是精修渲染，第二张是改前，后续实图中第一张是 V4 主样图。'
         '独立核对所有流程箭头是否同色、反馈是否靠虚线和走线可辨，另检查文字精简、跨模块内件对齐以及正文关系和小字辨识。'
         '说明哪些问题解决，哪些仍需改，写 review.json，包含 color、text_economy、inside_alignment、content 四项，每项给 status（pass 或 revise）和 evidence。只写当前目录。'
         +material, [version/'figure.png',before/'figure.png',*REFS])
review = json.loads((audit_dir/'review.json').read_text())
for key in ('color','text_economy','inside_alignment','content'):
    if review[key]['status'] not in {'pass','revise'} or not review[key]['evidence']:
        raise ValueError(f'Incomplete review: {key}')
write_json(ROOT/'result.json', {'version':version.name, 'review':review})
note(stage='complete', version=version.name)
