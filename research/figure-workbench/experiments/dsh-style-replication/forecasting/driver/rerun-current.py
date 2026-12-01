import json
import shutil

from PIL import Image
from run import GUIDE, INPUT, REFS, ROOT, TEXT, build, digest, note, session
from style_workflow import STYLE_STANCE, assess_style, prepare_revision, revision_instructions

before, audit, review = [ROOT/name for name in ('before','audit','review')]
draft = audit/'revision'
material = ('\n【Skill 和样图说明】\n'+GUIDE+'\n【图件要求】\n'+(INPUT/'figure-brief.txt').read_text()+
            '\n【主题】\n'+(ROOT/'theme.json').read_text()+'\n【正文】\n'+TEXT)
build(before)
baselines = {p:digest(p) for p in [*before.iterdir(),*INPUT.rglob('*')] if p.is_file()}
with session(audit, developer_instructions=STYLE_STANCE) as turn:
    first = assess_style(turn,before/'figure.png',REFS,audit,material)
    plan = prepare_revision(turn,first,before/'figure.png',REFS,audit,material)
    draft.mkdir()
    route = plan['route'] if plan else 'revision'
    if route != 'redesign':
        shutil.copyfile(before/'draw.py',draft/'draw.py')
        shutil.copyfile(before/'seed.json',draft/'seed.json')
    note(stage='revision-route',route=route,had_existing_source=(draft/'draw.py').exists())
    task = revision_instructions(plan,draft)
    turn('revise','在同一审改会话中只改一轮。'+task+
         '\n依据你本轮审查和作图 Skill，保留正文支持的技术关系，只写指定目录。'
         '\n【你的整图审查】\n'+json.dumps(first,ensure_ascii=False)+material,
         [before/'figure.png',*REFS])
build(draft)
if digest(draft/'figure.png') == baselines[before/'figure.png']:
    raise RuntimeError('No change in the rendered image')
with Image.open(before/'figure.png') as a, Image.open(draft/'figure.png') as b:
    b = b.resize((a.width, round(b.height*a.width/b.width)), Image.Resampling.LANCZOS)
    pair = Image.new('RGB',(2*a.width+28,max(a.height,b.height)),'white')
    pair.paste(a,(0,0))
    pair.paste(b,(a.width+28,0))
    pair.save(ROOT/'comparison.png')
with session(review, developer_instructions=STYLE_STANCE) as turn:
    final = assess_style(turn,draft/'figure.png',REFS,review,material,plan)
    selected = next(ref for ref in REFS if ref.name == final['reference'])
    turn('closeness',
         '附件顺序是改前、改后、样图。独立判断改稿相对改前是否更接近样图。按 color、frames、typography、arrows、internal_graphics 五项，'
         '写出三图中的证据，并为每项给 closer、same、farther 或 unverified。实际图形和绘图语义优先，单纯改了一项不等于更接近。'
         '最后给一个整图相对接近程度判断。只用中文写报告。', [before/'figure.png',draft/'figure.png',selected])
if any(digest(p)!=v for p,v in baselines.items()):
    raise RuntimeError('Baseline or inputs changed')
(ROOT/'result.json').write_text(json.dumps({'route':route,'before':first['verdict'],
    'after':final['verdict'],'requirements_met':final['requirements_met'],'draft':str(draft)},ensure_ascii=False))
