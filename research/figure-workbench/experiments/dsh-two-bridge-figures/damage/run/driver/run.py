from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from PIL import Image
from pptx import Presentation

from visual_review import VISUAL_CHECKS, review_visual
from style_workflow import STYLE_STANCE, assess_style, prepare_revision, revision_instructions

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/'input'
MODEL = os.getenv('FIGURE_MODEL', 'gpt-6.2-sol')
TIER = os.getenv('FIGURE_SERVICE_TIER', 'ultrafast')
REFERENCE_DIR = INPUT/'references'
MANIFEST = REFERENCE_DIR/'selected.txt'
if MANIFEST.is_file():
    paths = [line.strip() for line in MANIFEST.read_text().splitlines()
             if line.strip() and not line.lstrip().startswith('#')]
    REFS = [(REFERENCE_DIR/name).resolve() for name in paths]
    if any(not path.is_relative_to(REFERENCE_DIR) or not path.is_file() for path in REFS):
        raise ValueError('Invalid path in references/selected.txt')
else:
    REFS = sorted((REFERENCE_DIR/'参考图').glob('*.png'))
if len({p.name for p in REFS}) != len(REFS):
    raise ValueError('Reference image basenames must be distinct')
TEXT=(INPUT/'manuscript.txt').read_text()
SKILL=(INPUT/'SKILL.md').read_text()
GUIDE=SKILL+'\n\n'+(INPUT/'references'/'样式说明.md').read_text()
STAGE_SKILL_SECTIONS={'draw':'作图前','revise':'作图前','review':'交付前验收','visual-map':'交付前验收','visual-review':'交付前验收','whole-style-review':'交付前验收','whole-style-plan':'作图前'}

def skill_section(title):
    heading=f'## {title}'
    _, matched, tail=SKILL.partition(heading+'\n')
    if not matched:
        raise ValueError(f'Skill section missing: {heading}')
    content=tail.split('\n## ',1)[0].strip()
    if not content:
        raise ValueError(f'Skill section empty: {heading}')
    return content

def note(**item):
    with (ROOT/'events.jsonl').open('a') as f:
        print(json.dumps(item,ensure_ascii=False),file=f)
    print(json.dumps(item,ensure_ascii=False),flush=True)

def require(path):
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError(f'Missing output: {path}')

def render(directory):
    pptx = directory / "figure.pptx"
    require(pptx)
    with ZipFile(pptx) as archive:
        xml = archive.read("ppt/slides/slide1.xml")
        if xml.count(b"<p:sp>") + xml.count(b"<p:cxnSp>") < 12:
            raise RuntimeError("The PowerPoint does not contain enough native figure objects")
    subprocess.run(
        ["soffice", f"-env:UserInstallation={directory.as_uri()}/lo-profile",
         "--headless", "--convert-to", "pdf", "--outdir", str(directory), str(pptx)],
        check=True, capture_output=True, text=True, timeout=45,
    )
    pdf = directory / "figure.pdf"
    require(pdf)
    subprocess.run(
        ["pdftoppm", "-f", "1", "-l", "1", "-r", "230", "-png", "-singlefile",
         str(pdf), str(directory / "figure")],
        check=True, capture_output=True, text=True, timeout=30,
    )
    with Image.open(directory / "figure.png") as image:
        if image.width < 850 or any(lo == hi for lo, hi in image.convert("RGB").getextrema()):
            raise RuntimeError("Figure render is blank or too small")


@contextmanager
def session(cwd, developer_instructions=None):
    home=Path(os.environ['DSH_HOME'])
    grant=json.loads((home/'.credentials.yaml').read_text())['records']['llm-pi-ai/openai-codex']['payload']
    with tempfile.TemporaryDirectory(prefix='dsh-redesign-codex-') as local:
        proc=subprocess.Popen(['codex','app-server'],cwd=cwd,env=dict(os.environ,CODEX_HOME=local),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
        sequence=0

        def send(data):
            proc.stdin.write(json.dumps(data,ensure_ascii=False)+'\n')
            proc.stdin.flush()

        def receive():
            line=proc.stdout.readline()
            if not line:
                raise RuntimeError('Codex App Server closed')
            return json.loads(line)

        def rpc(method,params):
            nonlocal sequence
            sequence+=1
            send({'id':sequence,'method':method,'params':params})
            while True:
                event=receive()
                if event.get('id')==sequence:
                    if 'error' in event:
                        raise RuntimeError(f'{method}: {event["error"]}')
                    return event['result']

        try:
            rpc('initialize',{'clientInfo':{'name':'dsh-figure-redesign','version':'1.0'},'capabilities':{'experimentalApi':True}})
            send({'method':'initialized','params':{}})
            rpc('account/login/start',{'type':'chatgptAuthTokens','accessToken':grant['access'],'chatgptAccountId':grant['accountId']})
            params={'model':MODEL,'serviceTier':TIER,'cwd':str(cwd),'sandbox':'workspace-write','approvalPolicy':'never','ephemeral':True}
            if developer_instructions:
                params['developerInstructions'] = developer_instructions
            thread=rpc('thread/start',params)
            if thread.get('serviceTier')!=TIER:
                raise RuntimeError(f'Thread did not accept speed setting: {thread.get("serviceTier")}')
            thread_id=thread['thread']['id']

            def turn(stage,prompt,images=()):
                section=STAGE_SKILL_SECTIONS.get(stage)
                if section:
                    excerpt=skill_section(section)
                    prompt=f'【优先执行的 Skill 段落：{section}】\n{excerpt}\n\n{prompt}'
                    note(stage=stage,skill_section=section,skill_sha256=digest(INPUT/'SKILL.md'))
                note(stage=stage,status='started',model=MODEL,tier=TIER,thread=thread_id)
                items=[{'type':'text','text':prompt,'textElements':[]}]
                items.extend({'type':'localImage','path':str(image)} for image in images)
                rpc('turn/start',{'threadId':thread_id,'serviceTierForTurn':TIER,'input':items})
                messages=[]
                while True:
                    event=receive()
                    method=event.get('method')
                    params=event.get('params',{})
                    if 'id' in event and method:
                        send({'id':event['id'],'error':{'code':-32601,'message':'Unavailable in this run'}})
                    if method=='item/completed':
                        item=params.get('item',{})
                        if item.get('type')=='agentMessage':
                            messages.append(item.get('text',''))
                        if item.get('type')=='commandExecution':
                            note(stage=stage,command=item.get('command'),exit_code=item.get('exitCode'))
                    if method=='turn/completed':
                        result=params['turn']
                        note(stage=stage,status=result['status'],thread=thread_id)
                        (cwd/f'{stage}-reply.txt').write_text('\n\n'.join(messages))
                        if result['status']!='completed':
                            raise RuntimeError(f'{stage} failed: {result.get("error")}')
                        return
            yield turn
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def review_result(path, visual, whole_style):
    data=json.loads(path.read_text())
    keys=['layout','style','content']
    if [row.get('stage') for row in data['checks']]!=keys or data.get('theme') not in {'pass','revise'}:
        raise ValueError('Invalid review order or theme verdict')
    for row in data['checks']:
        if row.get('status') not in {'pass','revise','unverified'} or not all(str(row.get(key,'')).strip() for key in ('evidence','reference','test')):
            raise ValueError('Incomplete review evidence')
    if [row.get('id') for row in visual] != list(VISUAL_CHECKS):
        raise ValueError('视觉验收未覆盖全部项目')
    data['visual_checks']=visual
    data['overall_balance']=visual[0].get('overall_balance','unverified')
    data['whole_style']=whole_style
    data['accepted']=whole_style['verdict']=='pass' and whole_style.get('requirements_met') is not False and data['overall_balance']=='pass' and data['theme']=='pass' and all(
        row['status']=='pass' for row in [*data['checks'], *visual]
    )
    return data

def build(version):
    script=version/'draw.py'
    require(script)
    subprocess.run([sys.executable,str(script)],cwd=version,check=True,timeout=45,capture_output=True)
    if len(Presentation(version/'figure.pptx').slides)!=1:
        raise RuntimeError('Expected one slide')
    render(version)
    note(stage='render',version=version.name,pptx=digest(version/'figure.pptx'),png=digest(version/'figure.png'))

def main():
    hashes={str(p):digest(p) for p in INPUT.rglob('*') if p.is_file()}
    if len(REFS)<2:
        raise RuntimeError('Missing reference images')
    brief = INPUT/'figure-brief.txt'
    direction = brief.read_text().strip() if brief.is_file() else ''
    recommendation = ''
    if os.environ.get('FIGURE_SCAN') == '1':
        from plan import make_plan
        mapping = make_plan()
        if mapping['first_figure'] is None and not direction:
            (ROOT/'result.json').write_text(json.dumps({'accepted':False,'status':'no_figure_needed','plan':str(ROOT/'manuscript-plan'/'figure-plan.json')},ensure_ascii=False))
            return
        if mapping['first_figure'] is not None:
            selected = next(row for row in mapping['findings'] if row['after_paragraph']==mapping['first_figure'] and row['decision']=='figure')
            heading = '独立全稿审查建议，仅供比较；与明确用户要求冲突时，以用户要求为准' if direction else '全稿审查确定的首图职责'
            recommendation = f'\n【{heading}】\n'+json.dumps(selected,ensure_ascii=False)
    refs='；'.join(p.name for p in REFS)
    material=f'【用户要求】\n{direction or "遵循全稿图件规划与正文依据。"}\n【科研作图 Skill 与样图索引】\n{GUIDE}\n【带段号正文】\n{TEXT}\n样图顺序：{refs}。{recommendation}'
    concept=ROOT/'concept'
    concept.mkdir()
    with session(concept) as turn:
        turn('theme','你负责从正文定义首张图的主题，优先遵循收到的首图职责和本次图件要求。对比至少两个真正不同的主线，选择最有解释力且正文支持的一条，给出英文主题、对应正文段号、建议布局及图注。旧图和旧图注仅反映已有安排，布局与主题均可重定。不可把四种方法自动画成虚构的一条工程流水线。将结果写为 theme.json，包含 title、claim、paragraphs（正文段号整数数组）、alternatives、layout、caption。只写当前目录。\n'+material,REFS)
    theme=json.loads((concept/'theme.json').read_text())
    available={int(x) for x in re.findall(r'(?m)^(\d+)\. ',TEXT)}
    if not theme.get('title') or not theme.get('claim') or len(theme.get('alternatives',[]))<2 or not set(theme.get('paragraphs',[])) or not set(theme['paragraphs'])<=available or not theme.get('caption'):
        raise RuntimeError('Theme lacks manuscript evidence or alternatives')
    note(stage='theme',title=theme['title'],paragraphs=theme['paragraphs'])
    version=ROOT/'draft-00'
    version.mkdir()
    with session(version, developer_instructions=STYLE_STANCE) as turn:
        turn('draw','从空白画布实现下述选题。英文科研主图，单页约 150 mm 宽，交付本目录的 draw.py，独立运行时输出 figure.pptx。只用 python-pptx 原生可编辑对象画工程示意。先完成布局，再处理样式和内容。图内只保留必要英文标签。正文与样图如下。只写当前目录。\n【本轮主题】\n'+json.dumps(theme,ensure_ascii=False)+'\n'+material,REFS)
    build(version)
    prior_plan = None
    max_revisions = int(os.getenv('FIGURE_MAX_REVISIONS', '2'))
    if max_revisions < 0:
        raise ValueError('FIGURE_MAX_REVISIONS must be nonnegative')
    for revision in range(max_revisions+1):
        audit=ROOT/f'audit-{revision:02d}'
        audit.mkdir()
        with session(audit, developer_instructions=STYLE_STANCE) as turn:
            try:
                visual=review_visual(turn, version/'figure.png', REFS, audit, skill_section('交付前验收'))
            except (ValueError, TypeError, FileNotFoundError) as error:
                note(stage='visual-gate',version=version.name,accepted=False,error=str(error))
                visual=[{'id':key,'status':'unverified','reason':str(error)} for key in VISUAL_CHECKS]
            note(stage='visual-gate',version=version.name,checks=[(row['id'],row['status']) for row in visual])
            turn('review','第一幅是当前渲染成品，其余是库内样图。按布局、样式、内容的顺序执行本轮 Skill 验收。按约150 mm实际尺寸。判定主题是否服务正文列出的关键主张，并须验证是否满足本次图件要求和首图职责；若职责为通用架构，查明是否误将工程案例当主框架。写 review.json，形如 {"theme":"pass或revise","theme_evidence":"明确段号和依据","checks":[{"stage":"layout","status":"pass、revise 或 unverified","evidence":"成品部位与表现","reference":"实际样图特征","test":"改动对象及如何确认完成"},{"stage":"style", ...},{"stage":"content", ...}]}。根据问题给出整图重排或局部修改方案及前后验证。只写当前审阅目录。\n【主题】\n'+json.dumps(theme,ensure_ascii=False)+'\n【独立视觉验收】\n'+json.dumps(visual,ensure_ascii=False)+'\n'+material,[version/'figure.png',*REFS])
            try:
                whole_style = assess_style(turn, version/'figure.png', REFS, audit, material, prior_plan)
            except (ValueError, TypeError, KeyError, FileNotFoundError) as error:
                note(stage='whole-style-gate', version=version.name, error=str(error))
                whole_style = {'verdict':'unverified', 'overall':str(error)}
            result=review_result(audit/'review.json',visual,whole_style)
            note(stage='acceptance',version=version.name,accepted=result['accepted'],checks=[r['status'] for r in result['checks']],whole_style=whole_style['verdict'])
            if result['accepted'] or revision==max_revisions:
                break
            next_version=audit/'revision'
            next_version.mkdir()
            plan = prepare_revision(turn, whole_style, version/'figure.png', REFS, audit, material)
            if plan is None or plan['route'] != 'redesign':
                shutil.copyfile(version/'draw.py',next_version/'draw.py')
            note(stage='revision-route', version=version.name, route=plan['route'] if plan else 'revision')
            overall = result['overall_balance']
            priorities = {
                'revise': '本轮第一优先是重排整图模块框。重新分配主体占位、重心和留白，再做框内或样式调整。\n',
                'unverified': '本轮第一优先是对照完整实图补核整图空间分配，再确定整图重排还是局部调整。\n',
            }
            task = revision_instructions(plan, next_version)
            turn('revise', ('' if plan else priorities.get(overall, ''))+
                 '在同一审改会话中只改一轮。'+task+
                 f'保留已核实的技术内容。必要时修正已经查明的主题偏移和图注，并写 {next_version}/theme-update.json，含 title、claim、paragraphs、caption。只写指定版本。\n'+
                 json.dumps(result,ensure_ascii=False)+'\n'+material,[version/'figure.png',*REFS])
        destination=ROOT/f'draft-{revision+1:02d}'
        next_version.rename(destination)
        next_version=destination
        update=next_version/'theme-update.json'
        if update.exists():
            merged=theme | json.loads(update.read_text())
            if not merged.get('title') or not merged.get('claim') or not merged.get('caption') or not set(merged.get('paragraphs',[])) or not set(merged['paragraphs'])<=available:
                raise RuntimeError('Theme revision lacks valid manuscript evidence')
            theme=merged
        build(next_version)
        version=next_version
        prior_plan = plan or prior_plan
    if any(digest(Path(p))!=h for p,h in hashes.items()):
        raise RuntimeError('Source inputs changed')
    package=ROOT/('final' if result['accepted'] else 'candidate')
    package.mkdir()
    title=re.sub(r'[\\/:*?"<>|]',' ',theme['title']).strip()
    for suffix in ('pptx','pdf','png'):
        shutil.copyfile(version/f'figure.{suffix}',package/f'{title}.{suffix}')
    shutil.copyfile(version/'draw.py',package/'draw.py')
    (package/'theme.json').write_text(json.dumps(theme,ensure_ascii=False,indent=2)+'\n')
    if (audit/'comparisons.json').exists():
        proof=package/'visual-comparisons'
        proof.mkdir()
        shutil.copyfile(audit/'comparisons.json',proof/'comparisons.json')
        for key in VISUAL_CHECKS:
            shutil.copyfile(audit/f'{key}.png',proof/f'{key}.png')
    for report in ('style-review.json', 'style-plan.json'):
        if (audit/report).is_file():
            shutil.copyfile(audit/report, package/report)
    (package/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'result.json').write_text(json.dumps({'accepted':result['accepted'],'title':theme['title'],'package':str(package),'version':version.name},ensure_ascii=False,indent=2))
    note(stage='complete',accepted=result['accepted'],package=str(package),title=theme['title'])

if __name__=='__main__':
    main()
