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
    shape_names = ('Bridge Inputs', 'Representations', 'Models & Computation', 'Engineering Checks')
    groups = {shape.name:shape for shape in ppt.slides[0].shapes if shape.shape_type == 6}
    boxes = {name:[round(getattr(groups[name],key).mm,3) for key in ('left','top','width','height')] for name in shape_names}
    top = [xywh[1] for xywh in boxes.values()]
    bottom = [xywh[1]+xywh[3] for xywh in boxes.values()]
    # Allow only rounding noise in exported native coordinates.
    return {'page_mm':[ppt.slide_width.mm,ppt.slide_height.mm], 'boxes_mm':boxes,
            'top_span_mm':round(max(top)-min(top),3), 'bottom_span_mm':round(max(bottom)-min(bottom),3)}

before = top_level_boxes(baseline/'figure.pptx')
prompt = (
    '按最新 Skill 重做当前布局。第一张是改前图，后面三张是实际样图。'
    '原稿技术逻辑不变。允许把框和框内对象一起放大、收缩、换方向或移动，整体空间分配优先。'
    '预排过的框只是起点。把可用空间分给能说明工程机制的模块图示；借样图组织内容、可用边距与走线。'
    '本次主排要让输入、表征、计算、校核四框共享上沿和下沿，不能只对齐其中三框。相连模块保持主轴和端口整齐。'
    '这些四个 PPTX 顶层原生组的名称应固定为 Bridge Inputs, Representations, Models & Computation, Engineering Checks，供程序核对实际边界。'
    '使用 150 mm 宽的可编辑单页。只编辑当前目录的 draw.py，运行后在同目录输出 figure.pptx。'
    '另写 changes.json，给出实际框尺寸和变动的图示、为什么这么利用空间、对应样图中的做法。'
    '保持走线与文字净空，按终稿宽度自行预览。历史审阅作为设计输入。\n【上轮审阅】\n'+(baseline/'review.json').read_text()+material
)
with session(draft) as turn:
    for attempt in range(2):
        turn('revise',prompt,[baseline/'figure.png',*REFS])
        build(draft)
        try:
            after=top_level_boxes(draft/'figure.pptx')
            if max(after['top_span_mm'],after['bottom_span_mm'])>0.05:
                raise ValueError(f"主排框上沿最大偏差 {after['top_span_mm']} mm，下沿最大偏差 {after['bottom_span_mm']} mm")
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
