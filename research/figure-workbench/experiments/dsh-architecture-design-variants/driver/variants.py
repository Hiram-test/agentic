import json
from pathlib import Path
import re
import shutil

from gate import CHECKS, GUIDELINE, REVIEW_SHAPE, audit, read_required
from run import ROOT, REFS, build, digest, note, session

DESIGN_BRIEF = '充分发挥设计能力。'

def main():
    for p in (ROOT/'baseline'/'figure.png', *REFS):
        if not p.is_file():
            raise FileNotFoundError(p)
    context=read_required()
    immutable={p:digest(p) for p in (ROOT/'input').rglob('*') if p.is_file()}
    sources=ROOT/'design'
    sources.mkdir()
    options=[sources/'a',sources/'b']
    for option in options:
        option.mkdir()
    previous=ROOT/'baseline'/'figure.png'
    note(stage='design-trigger',round=1,instruction=DESIGN_BRIEF,references=[p.name for p in REFS],prior_layout_as_input=False)
    with session(sources) as turn:
        turn('design-variants', DESIGN_BRIEF+
            '''本次两版均从空白画布起步。先写下两个真正不同的版面思路，再实际制作两个版本，不可只是换色、边框或移动几个标签。两版之间至少改变主流程的空间组织和校核/反馈的布局；对照样图寻找丰满、均衡、读序清楚的表达，自行选择绘图方式。保持通用架构职责和原文支持的关系。分别写 a/draw.py、b/draw.py，两个脚本均在自身目录生成150 mm宽的单页可编辑 figure.pptx。将两种构图的区别、参考图和设计理由写 design.json。仅写当前目录。附图都是知识库中的实际样图，旧版布局不作为设计输入。'''+
            GUIDELINE+context, REFS)
    with (sources/'design.json').open() as file:
        if not json.load(file):
            raise ValueError('Missing layout rationale')
    for option in options:
        build(option)
    if digest(options[0]/'figure.png')==digest(options[1]/'figure.png'):
        raise ValueError('Rendered variants are identical')
    compare=ROOT/'compare'
    compare.mkdir()
    with session(compare) as turn:
        turn('compare-designs',
            '''独立比较三个实际渲染的图。第一幅为设计 A，第二幅为设计 B，第三幅是较早未通过的候选，余下为样图库中的正式论文图。先比较布局骨架、主阅读路径和校核/回路摆位；若新稿只是换样式，要照实记录。再分别按 Skill 判断丰满度、间距、视觉层级和内容真实性。选一个较好的方案供终审，可选旧版。仅写比较记录 selection.json，字段为 selected（a|b|baseline）、layout_difference（指明位置）、fullness_comparison、reference_evidence 和 decision_reason。选中只代表相对更好，不能据此判为交付。'''+GUIDELINE+context,
            [*(v/'figure.png' for v in options),previous,*REFS])
    chosen=json.loads((compare/'selection.json').read_text())
    candidate={'a':options[0],'b':options[1],'baseline':ROOT/'baseline'}[chosen['selected']]
    review_folder=ROOT/'audit'
    review_folder.mkdir()
    with session(review_folder) as turn:
        turn('delivery-review','第一幅为选中成图，随后三幅为样图库实际样图。你独立审查所选图，按 Skill 逐项给出证据，不使用前面的相对排名替代验收。图片原序见材料，成品为 '+str(candidate)+'。'+GUIDELINE+REVIEW_SHAPE+json.dumps(CHECKS,ensure_ascii=False)+context,[candidate/'figure.png',*REFS])
    report=audit(review_folder/'review.json')
    if any(digest(p)!=h for p,h in immutable.items()):
        raise ValueError('Source inputs changed')
    title=re.sub(r'[\\/:*?"<>|]',' ',json.loads((ROOT/'theme.json').read_text())['title']).strip()
    package=ROOT/('final' if report['accepted'] and chosen['selected']!='baseline' else 'candidate')
    package.mkdir()
    for ext in ('png','pdf','pptx'):
        artifact=candidate/f'figure.{ext}'
        if artifact.is_file():
            shutil.copyfile(artifact,package/f'{title}.{ext}')
    (package/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    result={'accepted':report['accepted'] and chosen['selected']!='baseline','selected':chosen['selected'],'package':str(package),'checks':[(i['id'],i['status']) for i in report['checks']]}
    (ROOT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    note(stage='complete',**result)

if __name__=='__main__':
    main()
