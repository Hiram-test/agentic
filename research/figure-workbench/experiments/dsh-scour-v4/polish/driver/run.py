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
         '用户认为整图用色太花，请收敛为统一的中性基调和少量有用途的强调色，优先共色，图示可以用形状与虚实区分。'
         '把剩余长说明压成必要标签或视觉分组，解释保存在 caption.txt。保留主要技术关系和三路对应图示的对齐。'
         '实际编辑本目录 draw.py，生成可编辑源件，写短记录。当前图复验：'
         + json.dumps({key: audit[key] for key in ('text_economy', 'inside_alignment', 'color')}, ensure_ascii=False)
         + material, [before/'figure.png',*REFS])
build(version)
audit_dir = ROOT/'audit'
audit_dir.mkdir()
with session(audit_dir, developer_instructions=STYLE_STANCE) as turn:
    turn('review', '第一张是精修渲染，第二张是改前，后续实图中第一张是 V4 主样图。'
         '独立判断精修后整图的色彩集中度、同级共色、文字精简、跨模块内件对齐以及正文关系和小字辨识。'
         '说明哪些问题解决，哪些仍需改，写 review.json，包含 color、text_economy、inside_alignment、content 四项，每项给 status（pass 或 revise）和 evidence。只写当前目录。'
         +material, [version/'figure.png',before/'figure.png',*REFS])
review = json.loads((audit_dir/'review.json').read_text())
for key in ('color','text_economy','inside_alignment','content'):
    if review[key]['status'] not in {'pass','revise'} or not review[key]['evidence']:
        raise ValueError(f'Incomplete review: {key}')
write_json(ROOT/'result.json', {'version':version.name, 'review':review})
note(stage='complete', version=version.name)
