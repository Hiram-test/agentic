import json
import shutil
import sys
from pathlib import Path

root, workflow, previous = map(Path, sys.argv[1:])
library = Path('/workspace/library-files/AI会议论文主图参照库 v1')
cases = [
    dict(id='segmentation', title='Bridge Surface Defect Segmentation', sample='01',
         scope='以桥面 RGB 图像和检查员的点或框为输入。图像编码一次，提示单独编码；图像特征与提示共同进入掩膜解码器，输出裂缝和剥落候选掩膜。检查员在叠加图上确认或调整提示；反馈仅更新提示，图像特征复用。示意关系，无性能结论。',
         nodes=[['Photo', 'Bridge deck RGB'], ['Image encoder', 'Cached features'], ['Mask decoder', 'Features + prompts'], ['Inspection overlay','Crack and spall masks'], ['Prompt encoder', 'Inspector points or boxes']],
         edges=[[0,'r',1,'l'],[1,'r',2,'l'],[2,'r',3,'l'],[4,'t',2,'b'],[3,'b',4,'r']]),
    dict(id='forecasting', title='Short-Term Building Energy Forecasting', sample='02',
         scope='用历史电表窗口编码用能状态。天气预报和日历作为条件，分别进入预测器；预测器用历史状态及两类条件输出未来 24 小时负荷曲线及预测区间。实际用能到达后，按观测更新下一次预测使用的历史窗口。预测区间为概念示意，无性能结论。',
         nodes=[['Meter history', 'Rolling observations'], ['State encoder', 'Historical demand'], ['Conditional forecaster', 'History + conditions'], ['24-hour load', 'Curve and interval'], ['Weather and calendar', 'Future conditions']],
         edges=[[0,'r',1,'l'],[1,'r',2,'l'],[2,'r',3,'l'],[4,'t',2,'b']]),
    dict(id='depth', title='Stereo Depth and Clearance Assessment', sample='03',
         scope='经过标定的左右相机图像分别校正，组成配对输入。双目匹配生成视差，结合标定计算深度；逐场景呈现校正图像和对应深度图。结合深度与相机标定把有效像素转换成三维点，再沿通道剖面测量净空。画虚构场景，不得给虚构测量数字或模型指标。图是带轻量处理说明的输入—结果对照。',
         nodes=[['Scene A', 'Rectified stereo pair'], ['Scene B', 'Rectified stereo pair'], ['Disparity A', 'Convert with calibration'], ['Disparity B', 'Convert with calibration'], ['Depth / clearance', 'Paired outputs']],
         edges=[[0,'b',2,'t'],[1,'b',3,'t'],[2,'r',4,'l'],[3,'l',4,'r']]),
]
seed = r'''
from pathlib import Path
import json
from pptx import Presentation
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Mm, Pt

p = Path(__file__).resolve().parent
case = json.loads((p/'seed.json').read_text())
prs = Presentation()
prs.slide_width, prs.slide_height = Mm(150), Mm(79)
slide = prs.slides.add_slide(prs.slide_layouts[6])

def label(text,x,y,w,h,size,color,bold=False):
    frame = slide.shapes.add_textbox(Mm(x),Mm(y),Mm(w),Mm(h)).text_frame
    frame.margin_top=frame.margin_bottom=frame.margin_left=frame.margin_right=0
    para=frame.paragraphs[0]
    para.alignment=PP_ALIGN.CENTER
    run=para.add_run()
    run.text=text
    run.font.name='Arial'
    run.font.size=Pt(size)
    run.font.bold=bold
    run.font.color.rgb=RGBColor.from_string(color)

if case['id']=='depth':
    boxes=[(8,12,53,18),(89,12,53,18),(8,49,49,19),(93,49,49,19),(61,51,28,16)]
    label('Stereo processing',40,3,70,7,14,'12253C',True)
elif case['id']=='forecasting':
    boxes=[(5,11,31,16),(40,11,31,16),(76,11,42,16),(111,41,33,19),(64,50,45,17)]
else:
    boxes=[(5,17,30,20),(41,17,30,20),(77,17,30,20),(113,17,32,20),(72,54,39,17)]
def port(box, end):
    x,y,w,h=box
    return {'l':(x,y+h/2),'r':(x+w,y+h/2),'t':(x+w/2,y),'b':(x+w/2,y+h)}[end]

for raw in case['edges']:
    s,si,e,ei=raw
    x,y=port(boxes[s],si)
    a,b=port(boxes[e],ei)
    line=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Mm(x),Mm(y),Mm(a),Mm(b))
    line.line.color.rgb=RGBColor.from_string('444444')
    line.line.width=Pt(1.1)
    arrow=OxmlElement('a:tailEnd')
    arrow.set('type','triangle')
    line._element.spPr.get_or_add_ln().append(arrow)
for i, ((title, body), (x,y,w,h)) in enumerate(zip(case['nodes'],boxes)):
    shape=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Mm(x),Mm(y),Mm(w),Mm(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb=RGBColor.from_string(('ECF1F7','EAF0F8','E8EFF8','E2ECF9','EEF3F8')[i])
    shape.line.color.rgb=RGBColor.from_string('65798B')
    shape.line.width=Pt(0.8)
    label(title,x+1,y+2,w-2,5,9,'23374B',True)
    label(body,x+1,y+9,w-2,4,7,'23374B')
if case['id']=='forecasting':
    label('Observed demand updates the next history window',8,70,134,5,8,'23374B')
prs.save(p/'figure.pptx')
'''
for case in cases:
    job=root/case['id']
    for folder in ('driver','before','input/references/参考图','audit','review'):
        (job/folder).mkdir(parents=True,exist_ok=True)
    for name in ('run.py','visual_review.py','style_workflow.py','agent.patch.yml'):
        shutil.copy2(workflow/'driver'/name,job/'driver'/name)
    for name in ('tool.mjs','rerun-current.py'):
        shutil.copy2(previous/'driver'/name,job/'driver'/name)
    shutil.copy2('/workspace/.agents/skills/academic-figure-design/SKILL.md',job/'input/SKILL.md')
    shutil.copy2(library/'样式说明.md',job/'input/references/样式说明.md')
    ref=next((library/'参考图').glob(f"{case['sample']}-*.png"))
    shutil.copy2(ref,job/'input/references/参考图'/ref.name)
    (job/'input/manuscript.txt').write_text('1. '+case['scope']+'\n')
    (job/'input/figure-brief.txt').write_text(
        f"题名：{case['title']}。本轮为可编辑科研图的样式迁移试验。初稿是合成测试图，内容以给出的机制说明为准。"
        '按所附同类样图提取可迁移的画法。英文标签，PPT 原生图形，保留技术关系。\n'
    )
    (job/'theme.json').write_text(json.dumps({'title':case['title'],'claim':case['scope']},ensure_ascii=False))
    (job/'before/draw.py').write_text(seed)
    (job/'before/seed.json').write_text(json.dumps(case,ensure_ascii=False))
    p=job/'driver/rerun-current.py'
    task=p.read_text().replace("baselines = {p:digest(p)", "build(before)\nbaselines = {p:digest(p)")
    task=task.replace("        shutil.copyfile(before/'draw.py',draft/'draw.py')", """        shutil.copyfile(before/'draw.py',draft/'draw.py')
        shutil.copyfile(before/'seed.json',draft/'seed.json')""")
    task=task.replace("    final = assess_style(turn,draft/'figure.png',REFS,review,material,plan)", """    final = assess_style(turn,draft/'figure.png',REFS,review,material,plan)
    selected = next(ref for ref in REFS if ref.name == final['reference'])
    turn('closeness',
         '附件顺序是改前、改后、样图。独立判断改稿相对改前是否更接近样图。按 color、frames、typography、arrows、internal_graphics 五项，'
         '写出三图中的证据，并为每项给 closer、same、farther 或 unverified。实际图形和绘图语义优先，单纯改了一项不等于更接近。'
         '最后给一个整图相对接近程度判断。只用中文写报告。', [before/'figure.png',draft/'figure.png',selected])""")
    p.write_text(task)
