import json
from pathlib import Path
import shutil

from pptx import Presentation
from run import ROOT, INPUT, GUIDE, TEXT, REFS, build, digest, note, review_result, session, skill_section
from visual_review import review_visual

draft = ROOT/'draft'
audit = ROOT/'audit'
baseline = ROOT/'baseline'
theme = json.loads((ROOT/'theme.json').read_text())
immutable = {p:digest(p) for p in INPUT.rglob('*') if p.is_file()}
material = ('\n【图件任务】\n'+(INPUT/'figure-brief.txt').read_text()+
            '\n【主题】\n'+json.dumps(theme,ensure_ascii=False)+
            '\n【Skill 与样图库说明】\n'+GUIDE+'\n【正文】\n'+TEXT+
            '\n【参考图顺序】\n'+'\n'.join(p.name for p in REFS))

def top_level_boxes(path):
    ppt = Presentation(path)
    if len(ppt.slides)!=1 or abs(ppt.slide_width.mm-150)>0.05:
        raise ValueError('Expected a single 150 mm wide slide')
    shape_names = ('Bridge Inputs', 'Representations', 'Models & Computation', 'Engineering Checks', 'Objectives & Requirements')
    groups = {shape.name:shape for shape in ppt.slides[0].shapes if shape.shape_type == 6}
    boxes = {name:[round(getattr(groups[name],key).mm,3) for key in ('left','top','width','height')] for name in shape_names}
    top = [boxes[name][1] for name in shape_names[:4]]
    bottom = [boxes[name][1]+boxes[name][3] for name in shape_names[:4]]
    req = boxes['Objectives & Requirements']
    controls = [boxes[name] for name in ('Models & Computation','Engineering Checks')]
    dx = [req[0]-min(box[0] for box in controls), req[0]+req[2]-max(box[0]+box[2] for box in controls)]

    # Allow only rounding noise in exported native coordinates.
    return {'page_mm':[ppt.slide_width.mm,ppt.slide_height.mm], 'boxes_mm':boxes,
            'top_span_mm':round(max(top)-min(top),3), 'bottom_span_mm':round(max(bottom)-min(bottom),3), 'requirements_edge_offsets_mm':[round(v,3) for v in dx]}

before = top_level_boxes(baseline/'figure.pptx')
prompt = (
    '按新 Skill 校正右上 Objectives & Requirements 框。第一图是本图，后续是样图。'
    '本次决定以该框所服务的两个主模块作为对齐依据：要求框左边与 Models & Computation 左边共线，右边与 Engineering Checks 右边共线。'
    '保留现有主排四框的共同上下沿和通用工程职责。相应调整要求框内标签和两条下行线路，使两条线仍从框内出发配准各自端口。'
    '其他对象以最小必要改动为准，避免引入新的接触或交叉误读。'
    '只编辑当前目录 draw.py，沿用五个相关 PPTX 原生组名称，运行后原样输出单页 figure.pptx。'
    '写 changes.json 说明成图框位与走线变化。只写本目录。'+material
)
with session(draft) as turn:
    for attempt in range(2):
        turn('revise',prompt,[baseline/'figure.png',*REFS])
        build(draft)
        try:
            after=top_level_boxes(draft/'figure.pptx')
            if max(after['top_span_mm'], after['bottom_span_mm'], *map(abs, after['requirements_edge_offsets_mm']))>0.05:
                raise ValueError(f"当前边缘偏差：{after['requirements_edge_offsets_mm']} mm；四主框上下沿偏差 {after['top_span_mm']}/{after['bottom_span_mm']} mm")
            break
        except (ValueError,KeyError) as error:
            if attempt:
                raise
            prompt+=f'\n程序实测显示 {error}。请基于上次输出重新调整框和内容，然后重新生成。'
(ROOT/'geometry.json').write_text(json.dumps({'before':before,'after':after},ensure_ascii=False,indent=2)+'\n')
note(stage='geometry',before_top=before['top_span_mm'],after_top=after['top_span_mm'],after_bottom=after['bottom_span_mm'])
with session(audit) as turn:
    visual=review_visual(turn,draft/'figure.png',REFS,audit,skill_section('交付前验收'))
    turn('review',
         '第一图为当前成图，其余是库内实图。独立按 Skill 查看布局、样式、内容。主题与原文的对应、连接和可编辑性须有证据。'
         '只写 review.json，JSON 为 {"theme":"pass|revise","theme_evidence":"...","checks":[{"stage":"layout",'
         '"status":"pass|revise|unverified","evidence":"...","reference":"...","test":"..."},{"stage":"style",...},{"stage":"content",...}]}。只审图。\n'+material,[draft/'figure.png',*REFS])
result=review_result(audit/'review.json',visual)
if any(digest(p)!=sha for p,sha in immutable.items()):
    raise ValueError('Inputs changed')
package=ROOT/('final' if result['accepted'] else 'candidate')
package.mkdir()
for suffix in ('png','pdf','pptx'):
    shutil.copyfile(draft/f'figure.{suffix}',package/f'{theme["title"]}.{suffix}')
(package/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
status={'accepted':result['accepted'],'overall':result['overall_balance'],'package':str(package)}
(ROOT/'result.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
note(stage='complete',**status)
