from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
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
def reference_files(directory, required=False):
    manifest = directory / 'selected.txt'
    if manifest.is_file():
        names = [line.strip() for line in manifest.read_text().splitlines()
                 if line.strip() and not line.lstrip().startswith('#')]
        files = [(directory/name).resolve() for name in names]
        if any(not path.is_relative_to(directory) or not path.is_file() for path in files):
            raise ValueError(f'Invalid reference image path in {manifest}')
    else:
        files = sorted((directory/'参考图').glob('*.png'))
    if len({p.name for p in files}) != len(files):
        raise ValueError('Reference image basenames must be distinct')
    if required and len(files) < 2:
        raise ValueError('At least two distinct reference images are required')
    for file in files:
        with Image.open(file) as opened:
            opened.verify()
    return files


REFS = reference_files(REFERENCE_DIR)
TEXT=(INPUT/'manuscript.txt').read_text()
SKILL=(INPUT/'SKILL.md').read_text()
GUIDE=SKILL+'\n\n'+(INPUT/'references'/'样式说明.md').read_text()
REFERENCE_SOURCE_SECTION = '参照库入口'
REFERENCE_DESIGN_SECTION = '按样图设计整图'
REFERENCE_DESIGN_STAGES = {'draw', 'whole-style-plan', 'revise'}
STAGE_SKILL_SECTIONS={'draw':'作图前','revise':'作图前','review':'交付前验收','visual-map':'交付前验收','visual-review':'交付前验收','whole-style-review':'交付前验收','whole-style-plan':'作图前'}

def skill_section(title, optional=False):
    heading=f'## {title}'
    _, matched, tail=SKILL.partition(heading+'\n')
    if optional and not matched:
        return ''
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


def dsh_login_parameters():
    home = Path(os.getenv('DSH_HOME', str(Path.home() / '.dsh'))).expanduser()
    try:
        records = json.loads((home / '.credentials.yaml').read_text())['records']
        grant = records['llm-pi-ai/openai-codex']['payload']
        access_token, account_id = grant['access'], grant['accountId']
        if not all(isinstance(value, str) and value.strip() for value in (access_token, account_id)):
            raise ValueError('Missing credential fields')
    except (OSError, ValueError, KeyError, TypeError):
        raise RuntimeError('No usable OpenAI Codex sign-in is stored in the selected DSH home.') from None
    return {'type': 'chatgptAuthTokens', 'accessToken': access_token, 'chatgptAccountId': account_id}


@contextmanager
def session(cwd, developer_instructions=None):
    env = dict(os.environ)
    auth = os.getenv('FIGURE_CODEX_AUTH', 'codex')
    if auth == 'dsh':
        login = dsh_login_parameters()
        with tempfile.TemporaryDirectory(prefix='dsh-figure-codex-') as login_home:
            env['CODEX_HOME'] = login_home
            with app_server(cwd, developer_instructions, env, login) as turn:
                yield turn
    elif auth == 'codex':
        if login_home := os.getenv('FIGURE_CODEX_HOME'):
            env['CODEX_HOME'] = str(Path(login_home).expanduser().resolve())
        with app_server(cwd, developer_instructions, env, None) as turn:
            yield turn
    else:
        raise ValueError('FIGURE_CODEX_AUTH must be codex or dsh')


@contextmanager
def app_server(cwd, developer_instructions, env, login):
    proc = subprocess.Popen(['codex','app-server'], cwd=cwd, env=env,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True)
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
                    if method == 'account/login/start':
                        raise RuntimeError('App Server rejected the stored DSH sign-in.')
                    raise RuntimeError(f'{method}: {event["error"]}')
                return event['result']

    try:
        rpc('initialize',{'clientInfo':{'name':'dsh-figure-redesign','version':'1.0'},'capabilities':{'experimentalApi':True}})
        send({'method':'initialized','params':{}})
        if login is not None:
            rpc('account/login/start', login)
        account=rpc('account/read',{'refreshToken':False})
        if account.get('account') is None and account.get('requiresOpenaiAuth', True):
            raise RuntimeError('Codex is not signed in. Run codex login in the selected Codex home.')
        params={'model':MODEL,'serviceTier':TIER,'cwd':str(cwd),'sandbox':'workspace-write','approvalPolicy':'never','ephemeral':True}
        if developer_instructions:
            params['developerInstructions'] = developer_instructions
        thread=rpc('thread/start',params)
        if thread.get('serviceTier')!=TIER:
            raise RuntimeError(f'Thread did not accept speed setting: {thread.get("serviceTier")}')
        thread_id=thread['thread']['id']

        def turn(stage,prompt,images=()):
            excerpts = []
            if stage in {'theme', 'reference-discovery'}:
                sources = skill_section(REFERENCE_SOURCE_SECTION, optional=True)
                if sources:
                    excerpts.append((REFERENCE_SOURCE_SECTION, sources))
            if stage in REFERENCE_DESIGN_STAGES:
                design = skill_section(REFERENCE_DESIGN_SECTION, optional=True)
                if design:
                    excerpts.append((REFERENCE_DESIGN_SECTION, design))
            if section := STAGE_SKILL_SECTIONS.get(stage):
                excerpts.append((section, skill_section(section)))
            for section, _ in excerpts:
                note(stage=stage, skill_section=section, skill_sha256=digest(INPUT/'SKILL.md'))
            prompt = ''.join(f'【优先执行的 Skill 段落：{section}】\n{excerpt}\n\n'
                             for section, excerpt in excerpts) + prompt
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

def write_json(path, payload):
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, encoding='utf-8', delete=False) as handle:
        pending = Path(handle.name)
        try:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
            handle.flush()
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)


def archive_incomplete(path):
    if path.exists():
        archive = Path(tempfile.mkdtemp(prefix=f'{path.name}-interrupted-', dir=path.parent))
        path.rename(archive / path.name)


def start_directory(path):
    archive_incomplete(path)
    path.mkdir()


def input_hashes():
    return {str(path.relative_to(INPUT)): digest(path) for path in INPUT.rglob('*') if path.is_file()}


def discover_references(library, reuse):
    destination = ROOT/'reference-discovery'
    if not reuse:
        start_directory(destination)
        brief = INPUT/'figure-brief.txt'
        direction = brief.read_text().strip() if brief.is_file() else ''
        with session(destination) as turn:
            turn('reference-discovery',
                 '从正文辨认主要部分的职责、串行步骤、并行支路、实际汇合、分流和反馈。'
                 '在用户挂载的知识库与随 Skill 提供的作图库里搜索匹配的原图。可用论文搜索时也可补充。'
                 '打开实际图像，按结构比较候选。把至少两张可读的原图保存在当前目录下，并写 selected.txt，'
                 '每行写一张相对于当前目录的图片路径。写 sources.json（数组，每项含 file、source、structural_match、'
                 'use），记录图号与来源、串并行匹配、主样图或辅助用途，另写 search-notes.md 说明查过的来源和不足。'
                 '只有图像实际可读取且来源可说明时才加入。本阶段交付原图和选图记录，绘制由后续会话完成。只在当前目录写文件。'
                 f'\n【已挂载知识库】\n{library}\n【图件任务】\n{direction}\n【科研作图 Skill】\n{SKILL}\n【正文】\n{TEXT}')
    require(destination/'selected.txt')
    files = reference_files(destination, required=True)
    require(destination/'search-notes.md')
    sources = json.loads((destination/'sources.json').read_text())
    if not isinstance(sources, list) or len(sources) != len(files):
        raise ValueError('Expected one provenance entry per selected reference')
    names = set()
    for item in sources:
        if not isinstance(item, dict) or not all(isinstance(item.get(key), str) and item[key].strip()
                                                for key in ('file', 'source', 'structural_match', 'use')):
            raise ValueError('Incomplete reference provenance')
        names.add((destination/item['file']).resolve())
    if names != set(files):
        raise ValueError('Reference provenance must cover exactly the selected images')
    note(stage='reference-discovery', references=[file.name for file in files], reused=reuse)
    return files


def task_material(recommendation):
    brief = INPUT/'figure-brief.txt'
    direction = brief.read_text().strip() if brief.is_file() else ''
    refs='；'.join(p.name for p in REFS)
    if REFS and REFS[0].is_relative_to(ROOT/'reference-discovery'):
        refs += '\n【自主选图来源与用途】\n' + (ROOT/'reference-discovery'/'sources.json').read_text()
    material=f'【用户要求】\n{direction or "遵循全稿图件规划与正文依据。"}\n【科研作图 Skill 与样图索引】\n{GUIDE}\n【带段号正文】\n{TEXT}\n候选样图索引：{refs}。{recommendation}'
    return material


def ordered_references(theme):
    primary = theme.get('primary_reference')
    return sorted(REFS, key=lambda ref: ref.name != primary)


def read_theme(path, available):
    theme = json.loads(path.read_text())
    if not isinstance(theme, dict):
        raise ValueError('Theme report must be a JSON object')
    if not theme.get('title') or not theme.get('claim') or len(theme.get('alternatives',[]))<2 or not set(theme.get('paragraphs',[])) or not set(theme['paragraphs'])<=available or not theme.get('caption'):
        raise RuntimeError('Theme lacks manuscript evidence or alternatives')
    match = theme.get('reference_match')
    if (theme.get('primary_reference') not in {ref.name for ref in REFS}
            or not isinstance(match, (str, dict)) or not match
            or (isinstance(match, str) and not match.strip())):
        raise RuntimeError('Theme must identify a supplied primary reference and explain its structural match.')
    return theme


def first_draft(available, resume=False):
    if len(REFS)<2:
        raise RuntimeError('Missing reference images')
    brief = INPUT/'figure-brief.txt'
    direction = brief.read_text().strip() if brief.is_file() else ''
    recommendation = ''
    if os.environ.get('FIGURE_SCAN') == '1':
        from plan import make_plan
        archive_incomplete(ROOT/'manuscript-plan')
        mapping = make_plan()
        if mapping['first_figure'] is None and not direction:
            write_json(ROOT/'result.json', {'accepted':False,'status':'no_figure_needed','plan':str(ROOT/'manuscript-plan'/'figure-plan.json')})
            return None
        if mapping['first_figure'] is not None:
            selected = next(row for row in mapping['findings'] if row['after_paragraph']==mapping['first_figure'] and row['decision']=='figure')
            heading = '独立全稿审查建议，仅供比较；与明确用户要求冲突时，以用户要求为准' if direction else '全稿审查确定的首图职责'
            recommendation = f'\n【{heading}】\n'+json.dumps(selected,ensure_ascii=False)
    material = task_material(recommendation)
    concept=ROOT/'concept'
    theme = None
    if resume and (concept/'theme.json').is_file():
        try:
            theme = read_theme(concept/'theme.json', available)
        except (ValueError, TypeError, KeyError, RuntimeError):
            pass
    if theme is None:
        start_directory(concept)
        with session(concept) as turn:
            turn('theme','你负责从正文定义首张图的主题，优先遵循收到的首图职责和本次图件要求。对比至少两个真正不同的主线，选择最有解释力且正文支持的一条，给出英文主题、对应正文段号、建议布局及图注。旧图和旧图注仅反映已有安排，布局与主题均可重定。不可把四种方法自动画成虚构的一条工程流水线。先从正文写清框架部分的数量及职责、串行步骤、并行支路与真实的汇合或分流。对照候选实图，按结构选择主样图，用户明定的主样图优先。将结果写为 theme.json，包含 title、claim、paragraphs（正文段号整数数组）、alternatives、layout、caption、primary_reference（主样图附件的原文件名）、reference_match（文本或对象，按图上部位解释哪些结构对应，哪些关系由正文重排）。只写当前目录。\n'+material,REFS)
        theme = read_theme(concept/'theme.json', available)
    refs = ordered_references(theme)
    note(stage='theme', title=theme['title'], paragraphs=theme['paragraphs'],
         primary_reference=theme['primary_reference'])
    version=ROOT/'draft-00'
    start_directory(version)
    with session(version, developer_instructions=STYLE_STANCE) as turn:
        turn('draw','从空白画布实现下述选题。英文科研主图，单页约 150 mm 宽，交付本目录的 draw.py，独立运行时输出 figure.pptx。只用 python-pptx 原生可编辑对象画工程示意。先用主题中指定的主样图（第一张附件）建立整图构图和视觉方案，按正文关系做布局小样，确认读序、主体占位和端口，再完成正式源件。图内只保留必要英文标签。正文与样图如下。只写当前目录。\n【本轮主题】\n'+json.dumps(theme,ensure_ascii=False)+'\n'+material,refs)
    build(version)
    return version, theme, recommendation


def reference_hashes():
    files = list(REFS)
    discovery = ROOT/'reference-discovery'
    if any(ref.is_relative_to(discovery) for ref in REFS):
        files.extend(discovery/name for name in ('selected.txt', 'sources.json', 'search-notes.md'))
    return {str(path.relative_to(ROOT)): digest(path) for path in files}


def checkpoint(path, hashes, settings, version, theme, recommendation, plan):
    verified = {name: digest(version/name) for name in ('draw.py', 'figure.pptx', 'figure.pdf', 'figure.png')}
    write_json(path, {'inputs': hashes, 'settings': settings, 'version': version.name,
                      'rendered': verified, 'theme': theme, 'recommendation': recommendation, 'plan': plan,
                      'references': reference_hashes()})


def main():
    resume = os.getenv('FIGURE_RESUME') == '1'
    if (ROOT/'result.json').is_file():
        if resume:
            return
        raise RuntimeError('Run already completed')
    hashes = input_hashes()
    available = {int(x) for x in re.findall(r'(?m)^(\d+)\. ', TEXT)}
    max_revisions = int(os.getenv('FIGURE_MAX_REVISIONS', '2'))
    if max_revisions < 0:
        raise ValueError('FIGURE_MAX_REVISIONS must be nonnegative')
    checkpoint_path = ROOT/'checkpoint.json'
    if library := os.getenv('FIGURE_REFERENCE_LIBRARY'):
        library = Path(library).expanduser().resolve()
        if not library.is_dir():
            raise ValueError('FIGURE_REFERENCE_LIBRARY must be a readable directory')
        reuse_discovery = resume and (ROOT/'reference-discovery'/'sources.json').is_file()
        try:
            REFS[:] = discover_references(library, reuse=reuse_discovery)
        except (OSError, ValueError, RuntimeError):
            if not reuse_discovery or checkpoint_path.is_file():
                raise
            REFS[:] = discover_references(library, reuse=False)
    settings = {'model': MODEL, 'tier': TIER, 'scan': os.getenv('FIGURE_SCAN'),
                'max_revisions': max_revisions}
    if library:
        settings['reference_library'] = str(library)
    prior_plan = None
    if resume and checkpoint_path.is_file():
        state = json.loads(checkpoint_path.read_text())
        if state['inputs'] != hashes or state['settings'] != settings:
            raise RuntimeError('Resume requires the original inputs, model, tier, scan and revision settings.')
        revision_start = int(state['version'].removeprefix('draft-'))
        version = ROOT/f'draft-{revision_start:02d}'
        if any(digest(version/name) != checksum for name, checksum in state['rendered'].items()):
            raise RuntimeError('Last completed render was modified after the checkpoint.')
        if state.get('references', reference_hashes()) != reference_hashes():
            raise RuntimeError('Selected reference images changed after the checkpoint.')
        theme, recommendation, prior_plan = state['theme'], state['recommendation'], state['plan']
        note(stage='resume', version=version.name)
    else:
        revision_start = 0
        first = first_draft(available, resume=resume)
        if first is None:
            return
        version, theme, recommendation = first
        checkpoint(checkpoint_path, hashes, settings, version, theme, recommendation, prior_plan)
    material = task_material(recommendation)
    refs = ordered_references(theme)
    style_refs = refs[:1] if theme.get('primary_reference') else refs
    if primary := theme.get('primary_reference'):
        material += f'\n本次主样图：{primary}。结构匹配依据：' + json.dumps(theme["reference_match"], ensure_ascii=False)
    for revision in range(revision_start, max_revisions+1):
        audit=ROOT/f'audit-{revision:02d}'
        start_directory(audit)
        with session(audit, developer_instructions=STYLE_STANCE) as turn:
            try:
                visual=review_visual(turn, version/'figure.png', refs, audit, skill_section('交付前验收'))
            except (ValueError, TypeError, FileNotFoundError) as error:
                note(stage='visual-gate',version=version.name,accepted=False,error=str(error))
                visual=[{'id':key,'status':'unverified','reason':str(error)} for key in VISUAL_CHECKS]
            note(stage='visual-gate',version=version.name,checks=[(row['id'],row['status']) for row in visual])
            turn('review','第一幅是当前渲染成品，其余是库内样图。按布局、样式、内容的顺序执行本轮 Skill 验收。按约150 mm实际尺寸。判定主题是否服务正文列出的关键主张，并须验证是否满足本次图件要求和首图职责；若职责为通用架构，查明是否误将工程案例当主框架。写 review.json，形如 {"theme":"pass或revise","theme_evidence":"明确段号和依据","checks":[{"stage":"layout","status":"pass、revise 或 unverified","evidence":"成品部位与表现","reference":"实际样图特征","test":"改动对象及如何确认完成"},{"stage":"style", ...},{"stage":"content", ...}]}。根据问题给出整图重排或局部修改方案及前后验证。只写当前审阅目录。\n【主题】\n'+json.dumps(theme,ensure_ascii=False)+'\n【独立视觉验收】\n'+json.dumps(visual,ensure_ascii=False)+'\n'+material,[version/'figure.png',*refs])
            try:
                whole_style = assess_style(turn, version/'figure.png', style_refs, audit, material, prior_plan)
            except (ValueError, TypeError, KeyError, FileNotFoundError) as error:
                note(stage='whole-style-gate', version=version.name, error=str(error))
                whole_style = {'verdict':'unverified', 'overall':str(error)}
            result=review_result(audit/'review.json',visual,whole_style)
            note(stage='acceptance',version=version.name,accepted=result['accepted'],checks=[r['status'] for r in result['checks']],whole_style=whole_style['verdict'])
            if result['accepted'] or revision==max_revisions:
                break
            next_version=audit/'revision'
            next_version.mkdir()
            plan = prepare_revision(turn, whole_style, version/'figure.png', refs, audit, material)
            if plan is None or plan['route'] != 'redesign':
                shutil.copyfile(version/'draw.py',next_version/'draw.py')
            note(stage='revision-route', version=version.name, route=plan['route'] if plan else 'revision')
            overall = result['overall_balance']
            priorities = {
                'revise': '本轮第一优先是重排整图模块框。重新分配主体占位、重心和留白，再做框内或样式调整。\n',
                'unverified': '本轮第一优先是对照完整实图补核整图空间分配，再确定整图重排还是局部调整。\n',
            }
            task = revision_instructions(plan, next_version)
            turn('revise', priorities.get(overall, '')+
                 '在同一审改会话中只改一轮。'+task+
                 f'保留已核实的技术内容。必要时修正已经查明的主题偏移和图注，并写 {next_version}/theme-update.json，含 title、claim、paragraphs、caption。只写指定版本。\n'+
                 json.dumps(result,ensure_ascii=False)+'\n'+material,[version/'figure.png',*refs])
        destination=ROOT/f'draft-{revision+1:02d}'
        archive_incomplete(destination)
        next_version.rename(destination)
        next_version=destination
        update=next_version/'theme-update.json'
        if update.exists():
            merged=theme | json.loads(update.read_text())
            if not merged.get('title') or not merged.get('claim') or not merged.get('caption') or not set(merged.get('paragraphs',[])) or not set(merged['paragraphs'])<=available:
                raise RuntimeError('Theme revision lacks valid manuscript evidence')
            theme = {**theme, **{key: merged[key] for key in ('title', 'claim', 'paragraphs', 'caption')}}
        build(next_version)
        version=next_version
        prior_plan = plan or prior_plan
        checkpoint(checkpoint_path, hashes, settings, version, theme, recommendation, prior_plan)
    if input_hashes() != hashes:
        raise RuntimeError('Source inputs changed')
    package=ROOT/('final' if result['accepted'] else 'candidate')
    start_directory(package)
    title=re.sub(r'[\\/:*?"<>|]',' ',theme['title']).strip()
    for suffix in ('pptx','pdf','png'):
        shutil.copyfile(version/f'figure.{suffix}',package/f'{title}.{suffix}')
    shutil.copyfile(version/'draw.py',package/'draw.py')
    if library:
        shutil.copyfile(ROOT/'reference-discovery'/'sources.json', package/'reference-sources.json')
        shutil.copyfile(ROOT/'reference-discovery'/'search-notes.md', package/'reference-search.md')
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
    if prior_plan is not None and not (package/'style-plan.json').exists():
        write_json(package/'style-plan.json', prior_plan)
    write_json(ROOT/'result.json', {'accepted':result['accepted'], 'title':theme['title'],
                                   'package':str(package), 'version':version.name})
    note(stage='complete',accepted=result['accepted'],package=str(package),title=theme['title'])

def stop_run(_signum, _frame):
    raise SystemExit(143)


if __name__=='__main__':
    signal.signal(signal.SIGTERM, stop_run)
    main()
