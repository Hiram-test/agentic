import json

from PIL import Image, ImageDraw

from run import ROOT, INPUT, REFS, GUIDE, TEXT, build, digest, note, session

before, after, acceptance = [ROOT/name for name in ('before','after','acceptance')]
primary = next(p for p in REFS if 'Latent-Diffusion' in p.name)
refs = [primary,*[p for p in REFS if p!=primary]]
context = ('\n【Skill 和样式说明】\n'+GUIDE+
           '\n【图件要求】\n'+(INPUT/'figure-brief.txt').read_text()+
           '\n【现有主题依据】\n'+(ROOT/'theme.json').read_text()+
           '\n【正文】\n'+TEXT+'\n【样图顺序】\n'+'、'.join(p.name for p in refs))
review_prompt = (
    '请按所附科研作图 Skill 和图件要求验收当前科研主图。第一张是当前成图，其余是可实际对照的样图，第二张是主要样图。'
    '先看整图和布局，再看样式，最后看内容。请独立判断整图视觉风格及其他验收项，引用图中和样图中对应位置。'
    '逐项说明是否通过、依据、可保留项与需改项。如需修改，记录可通过重渲染复验的优先方案。'
    '请用中文直接提交审查报告，本回合只审查。'
)
source_hash = digest(before/'draw.py')
baseline_hashes = {p:digest(p) for p in [*before.iterdir(),*INPUT.rglob('*')] if p.is_file()}
with session(after) as turn:
    turn('review', review_prompt+context, [before/'figure.png',*refs])
    first = (after/'review-reply.txt').read_text().strip()
    if not first:
        raise RuntimeError('Missing first review')
    turn('revise',
         '现在只做一轮实际修改。依据你刚才的审查和所附 Skill，编辑当前目录 draw.py，执行并生成单页可编辑 figure.pptx。'
         '落实你认为有必要的改动。原文支持的技术关系继续以正文为准。'
         '如有需要可调整骨架、框形和内部图形。请用你自己的判断落实优先项，再渲染验证。'
         '最终说明落实了哪些审查项并指出还有哪些未完成。只改当前目录。\n【本次会话的审查】\n'+first+context,
         [before/'figure.png',*refs])
if digest(after/'draw.py') == source_hash:
    raise RuntimeError('Drawing source did not change')
build(after)
if digest(before/'figure.png') == digest(after/'figure.png'):
    raise RuntimeError('Rendering did not change')
with Image.open(before/'figure.png') as left, Image.open(after/'figure.png') as right:
    resized = right.resize((left.width, round(right.height*left.width/right.width)), Image.Resampling.LANCZOS)
    pair = Image.new('RGB',(2*left.width+28, max(left.height,resized.height)+32),'#eaeaea')
    draw = ImageDraw.Draw(pair)
    draw.text((10,8),'Before',fill='black',font_size=18)
    draw.text((left.width+38,8),'After one revision',fill='black',font_size=18)
    pair.paste(left,(0,32))
    pair.paste(resized,(left.width+28,32))
    pair.save(ROOT/'comparison.png')
with session(acceptance) as turn:
    turn('review', review_prompt+context,[after/'figure.png',*refs])
if not (acceptance/'review-reply.txt').read_text().strip():
    raise RuntimeError('Missing fresh review')
if any(digest(p)!=h for p,h in baseline_hashes.items()):
    raise RuntimeError('Baseline or inputs changed')
(ROOT/'result.json').write_text(json.dumps({'before':'before/figure.png','after':'after/figure.png',
                                            'acceptance':'acceptance/review-reply.txt'}))
note(stage='finished',revision_count=1)
