import ast
from PIL import Image, ImageChops, ImageDraw
from workflow_run import ROOT, REFS, STYLE_STANCE, TEXT, build, session, skill_section, write_json

before, version = ROOT/'original', ROOT/'redrawn'
rules = skill_section('作图规则')
with session(version, developer_instructions=STYLE_STANCE) as turn:
    turn('revise', '本轮只画三幅框内小图，第一张附件是当前三幅裁图，后两张是 GNoME 与土木数字孪生实图。'
         '使用当前附带的最新 Skill。先看同宽样图及现有图示，按对象的含义选择可信的写实表达或灵动简洁的示意表达。'
         '三项分别是水位与流量、重复河床声学剖面、墩或桥面结构运动。重点是整体轮廓和线条组织；同组色彩统一，少用多块并排的浅填充。'
         '绘制者自行选表现方式，保留正文所需的辨识和关系。任何结构与信号保持示意性质，可用原生形状完成。'
         '只修改当前 draw.py 的 evidence_diagram 函数，可在函数内定义辅助函数。保持另外所有元素和文字原样。'
         '三幅图示各自限定在原框内，x 方向分别为 9–41、53–85、97–129 mm，y 方向为 39–50.5 mm。'
         '实际生成 PPTX 并渲染看图，按实际 150 mm 宽下的效果，必要时调整同一版。只在当前目录写。'
         + '\n【作图规则】\n'+rules+'\n【正文】\n'+TEXT, [before/'icons.png',*REFS])

def outside_icon_function(path):
    tree = ast.parse(path.read_text())
    tree.body = [node for node in tree.body
                 if not isinstance(node, ast.FunctionDef) or node.name != 'evidence_diagram']
    return ast.dump(tree)

if outside_icon_function(before/'draw.py') != outside_icon_function(version/'draw.py'):
    raise RuntimeError('Changes outside evidence_diagram')
build(version)
with Image.open(before/'figure.png') as past, Image.open(version/'figure.png') as current:
    past, current = past.convert('RGB'), current.convert('RGB')
    regions = [(76,349,383,464),(476,349,783,464),(875,349,1182,464)]
    diff = ImageChops.difference(past, current)
    for bounds in regions:
        if not diff.crop(bounds).getbbox():
            raise RuntimeError('One illustration did not change')
        ImageDraw.Draw(diff).rectangle((bounds[0], bounds[1], bounds[2]-1, bounds[3]-1), fill=(0,0,0))
    if diff.getbbox():
        raise RuntimeError(f'Changed pixels outside the three schematic crops: {diff.getbbox()}')
    panel = Image.new('RGB', (975, 244), 'white')
    for index, bounds in enumerate([(76,356,383,462),(476,356,783,462),(875,356,1182,462)]):
        panel.paste(past.crop(bounds), (index*325+8, 7))
        panel.paste(current.crop(bounds), (index*325+8, 131))
    panel.save(ROOT/'Icons Before and After.png')
write_json(ROOT/'result.json', {'version': version.name, 'updated': 3, 'outside_icons': 'unchanged'})
