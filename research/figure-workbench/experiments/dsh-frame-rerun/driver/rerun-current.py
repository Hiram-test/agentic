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
    p=draft/'frames.png'
    image.save(p)
    return p

with session(draft) as turn:
    instructions=(
        '先按 Skill 做模块框草案，第一幅是当前图，后续是实际样图。只安排版心、主体模块框、对齐关系及端口，不画框内内容。'
        '可以换整图骨架，由你选。版心边距没有提供具体数值，由你参考知识库指定。'
        '写 frames.json，格式 {"page_mm":[150,高度],"margins_mm":[左,上,右,下],"mainline":"读序",'
        '"modules":[{"label":"英文短标签","box_mm":[左,上,宽,高]}],'
        '"alignment":"各模块共享的轴或边","routes":"端口与留空依据","reference":"样图的可比部位与做法"}。'
        '格式统一用毫米，只写所在目录。\n'+skill_section('作图前')+material
    )
    for attempt in range(2):
        turn('frame-plan', instructions,[baseline,*REFS])
        try:
            frame=preview(json.loads((draft/'frames.json').read_text()))
            break
        except (ValueError, KeyError, TypeError, FileNotFoundError) as error:
            if attempt:
                raise
            instructions+=f'\n模块框文件未通过几何核对：{error}。请调整并重写。'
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
