import json
from pathlib import Path
import shutil

from PIL import Image, ImageDraw
from run import ROOT, INPUT, GUIDE, TEXT, REFS, build, digest, note, review_result, session, skill_section
from visual_review import review_visual

draft=ROOT/'draft'
audit=ROOT/'audit'
baseline=ROOT/'baseline'/'figure.png'
theme=json.loads((ROOT/'theme.json').read_text())
material=('\n【图件任务】\n'+(INPUT/'figure-brief.txt').read_text()+
          '\n【主题】\n'+json.dumps(theme,ensure_ascii=False)+
          '\n【Skill 与样图说明】\n'+GUIDE+'\n【正文】\n'+TEXT+
          '\n【样图顺序】\n'+'\n'.join(p.name for p in REFS))
source=digest(INPUT/'manuscript.docx')

def preview(plan):
    width,height=plan['page_mm']
    left,top,right,bottom=plan['margins_mm']
    if width != 150 or not 30<=height<=180 or min(left,top,right,bottom)<0:
        raise ValueError('Invalid page or margins')
    if left+right>=width or top+bottom>=height or len(plan['modules'])<3:
        raise ValueError('Empty usable area or missing modules')
    image=Image.new('RGB',(round(width*8),round(height*8)),'white')
    draw=ImageDraw.Draw(image)
    def pix(coords):
        return tuple(round(x*8) for x in coords)
    body=(left,top,width-right,height-bottom)
    draw.rectangle(pix(body),outline='#999999',width=2)
    for module in plan['modules']:
        x,y,w,h=module['box_mm']
        if w<=0 or h<=0 or x<left-.1 or y<top-.1 or x+w>width-right+.1 or y+h>height-bottom+.1:
            raise ValueError(f'Module outside body: {module["label"]}')
        draw.rectangle(pix((x,y,x+w,y+h)),fill='#ecf4fa',outline='#325b77',width=2)
        draw.text(pix((x+1,y+1)),module['label'],fill='black',font_size=16)
    routes=plan['connection_preview']
    if len(routes)<4:
        raise ValueError('连接占位不足，草案上必须看见主线和支路')
    for route in routes:
        points=route['points_mm']
        if len(points)<2 or any(not 0<=x<=width or not 0<=y<=height for x,y in points):
            raise ValueError('线路点不足或超出画布')
        color='#466987' if route.get('kind')=='main' else '#777777'
        draw.line([pix(pair) for pair in points],fill=color,width=3)
        x,y=points[-1]
        draw.ellipse(pix((x-.27,y-.27,x+.27,y+.27)),fill=color)
    for reserved in plan.get('reserved',[]):
        x,y,w,h=reserved['box_mm']
        if w<=0 or h<=0 or x<0 or y<0 or x+w>width or y+h>height:
            raise ValueError('功能留白标记超出画布')
        draw.rectangle(pix((x,y,x+w,y+h)),outline='#aaa',width=1)
        draw.text(pix((x+.6,y+.5)),reserved['label'],fill='#555',font_size=14)
    p=draft/'frames.png'
    image.save(p)
    return p

with session(draft) as turn:
    instructions=(
        '先按 Skill 做模块框草案，第一幅是上轮框架，后续是实际样图。先按上一份审阅重新安排模块骨架，为可见的主线、反馈、图例留出紧凑通道。框架可以改变读序的空间方向、决策位置、比例和画布高度。仅做框及走线占位。'
        '可以换整图骨架，由你选。版心边距没有提供具体数值，由你参考知识库指定。'
        '写 frames.json，格式 {"page_mm":[150,高度],"margins_mm":[左,上,右,下],"mainline":"读序",'
        '"modules":[{"label":"英文短标签","box_mm":[左,上,宽,高]}],'
        '"alignment":"各模块共享的轴或边","routes":"端口与留空依据","reference":"样图的可比部位与做法","connection_preview":[{"kind":"main 或 side","points_mm":[[x,y],[x,y]]}],"reserved":[{"label":"功能英文短名","box_mm":[x,y,w,h]}]}。connection_preview 画出主线及重要支路的实际折点，reserved 标出图例等功能空区。'
        '格式统一用毫米，只写所在目录。\n'+skill_section('作图前')+material+
        '\n【上轮独立框架审核】\n'+(ROOT/'baseline'/'observations.json').read_text()
    )
    for attempt in range(1,3):
        turn('frame-plan', instructions, [baseline,*REFS])
        try:
            plan=json.loads((draft/'frames.json').read_text())
            frame=preview(plan)
        except (ValueError, KeyError, TypeError, FileNotFoundError) as error:
            instructions+=f'\n模块框文件未通过几何核对：{error}。请调整并重写。'
            continue
        review_dir=ROOT/f'frame-audit-{attempt:02d}'
        review_dir.mkdir()
        shutil.copyfile(draft/'frames.json',review_dir/'frames.json')
        shutil.copyfile(frame,review_dir/'frames.png')
        with session(review_dir) as assess:
            assess('frame-review',
                   '第一图是待审模块框草案，余下是知识库实图。由于这是框架阶段，只对照整图的主体模块分布、视觉重心、各方向的空间分配和功能留白。status 仅表示当前框架的整体空间分配是否成立。通过允许进入绘图阶段；成品交付性和未画的框内细节属于后续阶段。'
                   '以实际样图的可见做法为参照，读取 frames.json 的框位及走线用途，不把文字说明当成视觉证据。'
                   '输出 frame-review.json，字段 status（pass|revise|unverified）、candidate_evidence、reference_evidence、next_change，后三项均为具体文字。'
                   '只写当前目录。\n'+skill_section('交付前验收')+'\n【样图顺序】\n'+'\n'.join(r.name for r in REFS),
                   [review_dir/'frames.png',*REFS])
        try:
            frame_check=json.loads((review_dir/'frame-review.json').read_text())
            if frame_check.get('status') not in ('pass','revise','unverified') or not all(
                    isinstance(frame_check.get(k),str) and frame_check[k].strip()
                    for k in ('candidate_evidence','reference_evidence','next_change')):
                raise ValueError('缺少整图判定或样图证据')
        except (ValueError,TypeError,FileNotFoundError) as error:
            frame_check={'status':'unverified','next_change':str(error)}
        note(stage='frame-gate',attempt=attempt,status=frame_check['status'])
        if frame_check['status']=='pass':
            break
        instructions+=f'\n上轮独立框架审核：{json.dumps(frame_check,ensure_ascii=False)}。先修整图空间分配，再送审。'
    else:
        (ROOT/'result.json').write_text(json.dumps({'accepted':False,'reason':'框架整体验收未通过','last_frame':str(draft/'frames.png')},ensure_ascii=False,indent=2)+'\n')
        raise SystemExit(0)
    turn('draw',
         '以已生成的模块框草案为布局依据，填入正文支持的工程图示和标签。第一张是框草案，后面是样图。'
         '比较同排同列模块边界，保证框内净空；需要调整框时说明理由和改动。'
         '用原生可编辑对象。写 draw.py，可在脚本所在目录生成单页 figure.pptx。另写 changes.json 记录实际设计和与样图的对应。'
         '只写当前目录。\n'+(draft/'frames.json').read_text()+material,[frame,*REFS])
build(draft)
with session(audit) as turn:
    visual=review_visual(turn,draft/'figure.png',REFS,audit,skill_section('交付前验收'))
    turn('review',
         '第一图为当前成图，其余是库内实图。独立核对图件能否交付，按布局、样式、内容依次查看。'
         '主题与原文的对应、连接和可编辑性须有证据。只写 review.json，JSON 为'
         '{"theme":"pass|revise","theme_evidence":"...","checks":[{"stage":"layout","status":"pass|revise|unverified",'
         '"evidence":"...","reference":"...","test":"..."},{"stage":"style",...},{"stage":"content",...}]}。'
         '模型的证据为本轮成图与实际样图。不要改图。\n'+material,[draft/'figure.png',*REFS])
result=review_result(audit/'review.json',visual)
if digest(INPUT/'manuscript.docx')!=source:
    raise ValueError('Manuscript changed')
package=ROOT/('final' if result['accepted'] else 'candidate')
package.mkdir()
for suffix in ('png','pdf','pptx'):
    shutil.copyfile(draft/f'figure.{suffix}',package/f'{theme["title"]}.{suffix}')
(package/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
status={'accepted':result['accepted'],'package':str(package),'checks':[(r['id'],r['status']) for r in visual]}
(ROOT/'result.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
note(stage='complete',**status)
