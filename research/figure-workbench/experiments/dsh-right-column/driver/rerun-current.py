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
    shape_names = ('Bridge Inputs', 'Representations', 'Models & Computation', 'Engineering Checks', 'Objectives & Requirements', 'Decision Support')
    groups = {shape.name:shape for shape in ppt.slides[0].shapes if shape.shape_type == 6}
    boxes = {name:[round(getattr(groups[name],key).mm,3) for key in ('left','top','width','height')] for name in shape_names}
    top = [boxes[name][1] for name in shape_names[:4]]
    bottom = [boxes[name][1]+boxes[name][3] for name in shape_names[:4]]
    req = boxes['Objectives & Requirements']
    controls = [boxes[name] for name in ('Models & Computation','Engineering Checks')]
    dx = [req[0]-min(box[0] for box in controls), req[0]+req[2]-max(box[0]+box[2] for box in controls)]

    check = boxes['Engineering Checks']
    decision = boxes['Decision Support']
    decision_offsets = [decision[0]-check[0], decision[0]+decision[2]-check[0]-check[2]]
    check_axis = check[0]+check[2]/2
    flow = groups['Main information flow']
    downward = [item for item in flow.shapes if item.top.mm >= bottom[-1]-0.05]
    if len(downward) != 1:
        raise ValueError('Expected one downward arrow in the main information flow group')
    arrow = downward[0]
    arrow_offset = arrow.left.mm+arrow.width.mm/2-check_axis

    # Allow only rounding noise in exported native coordinates.
    return {'page_mm':[ppt.slide_width.mm,ppt.slide_height.mm], 'boxes_mm':boxes,
            'top_span_mm':round(max(top)-min(top),3), 'bottom_span_mm':round(max(bottom)-min(bottom),3), 'requirements_edge_offsets_mm':[round(v,3) for v in dx],
            'decision_edge_offsets_mm':[round(v,3) for v in decision_offsets],
            'decision_arrow_axis_offset_mm':round(arrow_offset,3)}

before = top_level_boxes(baseline/'figure.pptx')
prompt = (
    '本轮局部校正右下 Decision Support 与上方 Engineering Checks 的纵向列。第一图是本图，后续是样图。'
    '以校核框的左右沿为基准，令决策框两边分别共线、两框同宽居中，并让框内说明随框居中。'
    '实线下行箭头放在两框共同中轴，保持上下端口配准。检查左侧条件反馈线与决策框及文字的净空，必要时调整折点。'
    '保留原有语义、主排四框的上下沿和上方要求框的跨度。'
    '仅编辑本目录的 draw.py，保留原生 PPTX 大组名称，再生成单页 figure.pptx。'
    '写 changes.json 说明成图框位与走线变化。只写本目录。'+material
)
with session(draft) as turn:
    for attempt in range(2):
        turn('revise',prompt,[baseline/'figure.png',*REFS])
        build(draft)
        try:
            after=top_level_boxes(draft/'figure.pptx')
            offsets = [after['top_span_mm'], after['bottom_span_mm'],
                       *after['requirements_edge_offsets_mm'], *after['decision_edge_offsets_mm'],
                       after['decision_arrow_axis_offset_mm']]
            if max(map(abs, offsets))>0.05:
                raise ValueError(f"导出的模块或箭头几何偏差 {offsets} mm")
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
