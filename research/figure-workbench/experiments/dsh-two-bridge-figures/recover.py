from run import *

def main():
    hashes = {str(p): digest(p) for p in INPUT.rglob('*') if p.is_file()}
    direction = (INPUT / 'figure-brief.txt').read_text().strip()
    refs = '；'.join(p.name for p in REFS)
    material = f'【用户要求】\n{direction}\n【科研作图 Skill 与样图索引】\n{GUIDE}\n【带段号正文】\n{TEXT}\n样图顺序：{refs}'
    theme = json.loads((ROOT/'concept'/'theme.json').read_text())
    available = {int(x) for x in re.findall(r'(?m)^(\d+)\. ', TEXT)}
    prior_plan = None
    version = ROOT/'draft-00'
    draft = ROOT/'draft-01'
    initial = ROOT/'audit-00'
    interrupted = initial/'revision'
    if not (version/'figure.png').is_file():
        build(version)
    saved = initial/'style-plan.json'
    if saved.is_file():
        candidate_plan = json.loads(saved.read_text())
        if 'route' in candidate_plan and 'reference' in candidate_plan:
            prior_plan = candidate_plan
    if not (draft/'draw.py').is_file() and (interrupted/'draw.py').is_file() and (interrupted/'figure.pptx').is_file():
        interrupted.rename(draft)
    note(stage='resume', version='draft-01' if (draft/'draw.py').is_file() else 'draft-00')
    for revision in ([1] if (draft/'draw.py').is_file() else [0, 1]):
        if revision == 1:
            version = draft
            update = draft/'theme-update.json'
            if update.exists():
                merged = theme | json.loads(update.read_text())
                if not all(merged.get(key) for key in ('title', 'claim', 'caption', 'paragraphs')) or not set(merged['paragraphs']) <= available:
                    raise RuntimeError('Theme revision lacks manuscript evidence')
                theme = merged
            if not (draft/'figure.png').is_file():
                build(draft)
        audit = ROOT/f'audit-{revision:02d}-resumed'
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
            if result['accepted'] or revision == 1:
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
        next_version.rename(draft)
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
