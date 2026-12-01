"""Assess the whole figure and turn a style mismatch into a drawing plan."""

import json

from PIL import Image

DIMENSIONS = ('color', 'frames', 'typography', 'arrows', 'internal_graphics')
VERDICTS = {'pass', 'local', 'redesign', 'unverified'}
STATUS = {'match', 'mismatch', 'unverified'}
STYLE_STANCE = (
    '首稿和重画前，用选定主样图确定整图构图、视觉主次和画法，再按正文关系设计布局及连接。'
    '科研图稿应沿用这个方案的视觉语言，包括字体角色和箭头画法。'
    '图内保留必要短标签，以分组、端口、关系线和有技术含义的图示承担解释。校核相邻模块对应内件的边界，无法齐边时按共轴、居中或有依据的留白处理。'
    '以样图实图的可见做法为依据，格式默认值用于样图没有给出依据的细节。'
    '审查发现的偏差必须进入改图方案；改后依据成图与源件证据逐项验收。'
    '保留视觉差异须有明确用户要求、工程语义或出版要求。'
)

AUDIT_INSTRUCTIONS = (
    '先独立判断整图视觉风格，依据 Skill 的样图标准。对照同宽整图，判断配色、框形及描边、字形与字重、'
    '箭头的图形语言、内部元素画法如何共同形成整图观感。逐项引用两图可定位的证据，再给整图判定。'
    '差距如果来自多项共同的画法，修好间距、对齐或尺寸之后仍然存在，判 redesign（整图重新设计）；'
    '仅有局部差异且其余整图风格已符合样图标准时判 local；整体已达标判 pass；证据不足判 unverified。'
    '允许保留有技术依据的差异，分别写明依据及保留这些差异后整图为何仍能达标。不得以基础格式合规替代整图判断。'
    '配色与文字样式按知识库选定的实际样图逐项验收。所有流程箭头的箭身和箭尖按黑色（#000000）验收。'
    '字体核对标题、模块标签、操作标签的字形、字号比例、字重及位置。箭头核对主线、次线、反馈的箭身、'
    '箭头形状、线宽、线型及实际接入位置。任何一项明确未达到样图标准时，整图不允许为 pass。'
    '只写 style-review.json，字段 reference（所选样图原文件名）、verdict、overall（整图证据和裁定理由）、'
    'dimensions（以下五个键各含 candidate、reference、difference 三个非空字符串及 status（match|mismatch|unverified））：'
    + ', '.join(DIMENSIONS)
)

PLAN_INSTRUCTIONS = (
    '先把审查意见转换成绘图要求，下一回合同一会话逐条执行。'
    '从判定所用的样图提取可迁移的整图视觉规则，为当前图设计互相协调的配色、框体、字重、箭头和框内元素。'
    '配色与文字样式按知识库选定的实际样图设计。所有流程箭头的箭身和箭尖统一为黑色（#000000）。'
    '先根据整图空间分配决定是否重排，再给出视觉主次、正文支持且必须保留的工程关系、同宽复验方法。'
    '先确定真实的汇合、共同出口和分流点，再按主样图安排共边、共轴和端口。'
    '对确有理由继承的做法，指出它在新方案中如何发挥作用。'
    '只写 style-plan.json，字段 composition、technical_invariants、verification 均为非空字符串，'
    'dimensions 包含以下五个键，每项为对象。字段 target 指样图部位与要复用的具体画法；action 指待改对象与绘图操作；proof 指渲染后可定位的复验证据，三项均为非空字符串。每项 mode 为 change 或 retain。字体须规定各角色的字体、字重和字号比例。箭头须规定各流类的箭身、箭头形状、线宽、线型与实际接入对象。仅为端点和线型无法给出的条件或附加作用安排箭头标签。自绘图示须有同组占位、主次线重和缩印辨识依据。有明确偏差的项必须实际修改：' + ', '.join(DIMENSIONS)
)


def _validate_text_fields(obj, fields):
    if not isinstance(obj, dict) or any(
        not isinstance(obj.get(field), str) or not obj[field].strip() for field in fields
    ):
        raise ValueError('Missing required evidence: ' + ', '.join(fields))


def _read_report(turn, stage, prompt, images, path, validate):
    for attempt in range(2):
        turn(stage, prompt, images)
        try:
            report = json.loads(path.read_text())
            validate(report)
            return report
        except (ValueError, TypeError, KeyError, FileNotFoundError) as error:
            if attempt:
                raise
            prompt += f'\n请补全输出文件及字段。程序校验结果：{error}'


def assess_style(turn, candidate, refs, audit, material, plan=None):
    if plan:
        refs = [next(ref for ref in refs if ref.name == plan['reference'])]
    pairs = []
    with Image.open(candidate) as source:
        width = source.width
        for i, ref in enumerate(refs, 1):
            with Image.open(ref) as reference:
                right = reference.convert('RGB').resize(
                    (width, round(reference.height * width / reference.width)),
                    Image.Resampling.LANCZOS,
                )
                pair = Image.new('RGB', (2 * width + 24, max(source.height, right.height)), 'white')
                pair.paste(source.convert('RGB'), (0, 0))
                pair.paste(right, (width + 24, 0))
                path = audit / f'whole-style-{i}.png'
                pair.save(path)
                pairs.append(path)

    def validate(report):
        _validate_text_fields(report, ('reference', 'verdict', 'overall'))
        if report['reference'] not in {ref.name for ref in refs} or report['verdict'] not in VERDICTS:
            raise ValueError('Invalid reference filename or verdict')
        for dimension in DIMENSIONS:
            item = report['dimensions'][dimension]
            _validate_text_fields(item, ('candidate', 'reference', 'difference', 'status'))
            if item['status'] not in STATUS:
                raise ValueError(f'Invalid style status for {dimension}')
            if plan:
                _validate_text_fields(item, ('implementation_evidence',))
                if item.get('implementation') not in {'implemented', 'missing', 'unverified'}:
                    raise ValueError(f'Invalid implementation status for {dimension}')

    prompt = (
        AUDIT_INSTRUCTIONS + '\n首图是待审图，后续每张左侧为待审图，右侧为对应样图。对应顺序：'
        + '、'.join(ref.name for ref in refs) + '\n' + material
    )
    if plan:
        targets = {dimension: {key: item[key] for key in ('target', 'proof')}
                   for dimension, item in plan['dimensions'].items()}
        prompt += (
            '\n【上轮定下的样图目标与复验依据】\n' + json.dumps(targets, ensure_ascii=False) +
            '\n逐项以当前成图复验。每项再写 implementation（implemented|missing|unverified）及'
            ' implementation_evidence（成图位置与观察值）。不可凭修改说明判落实。'
            f'可检查相邻的 {candidate.with_suffix(".pdf")} 及 {candidate.with_suffix(".pptx")}。'
        )
    report = _read_report(turn, 'whole-style-review', prompt, [candidate, *pairs],
                          audit / 'style-review.json', validate)
    return enforce_style_gate(report, plan)


def enforce_style_gate(report, plan):
    items = report['dimensions'].values()
    mismatch = sum(item['status'] == 'mismatch' or item.get('implementation') == 'missing'
                   for item in items)
    unknown = any(item['status'] == 'unverified' or item.get('implementation') == 'unverified'
                  for item in items)
    report['model_verdict'] = report['verdict']
    if report['verdict'] == 'pass' and (mismatch or unknown):
        report['verdict'] = 'redesign' if mismatch > 1 else 'local' if mismatch else 'unverified'
    report['requirements_met'] = None if plan is None else (
        not mismatch and not unknown and all(item.get('implementation') == 'implemented' for item in items)
    )
    return report


def prepare_revision(turn, style, candidate, refs, audit, material):
    if style['verdict'] not in {'redesign', 'local'} or 'dimensions' not in style:
        return None
    selected = next(ref for ref in refs if ref.name == style['reference'])

    def validate(plan):
        _validate_text_fields(plan, ('composition', 'technical_invariants', 'verification'))
        for dimension in DIMENSIONS:
            item = plan['dimensions'][dimension]
            _validate_text_fields(item, ('target', 'action', 'proof', 'mode'))
            if item['mode'] not in {'change', 'retain'}:
                raise ValueError(f'Invalid plan mode for {dimension}')
            prior = style['dimensions'][dimension]
            if (prior['status'] == 'mismatch' or prior.get('implementation') == 'missing') and item['mode'] != 'change':
                raise ValueError(f'Plan drops observed mismatch: {dimension}')

    plan = _read_report(
        turn, 'whole-style-plan',
        PLAN_INSTRUCTIONS + '\n【你的整图风格判定】\n' + json.dumps(style, ensure_ascii=False) + material,
        [candidate, selected], audit / 'style-plan.json', validate,
    )
    plan.update(reference=selected.name, route=style['verdict'])
    (audit / 'style-plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2)+'\n')
    return plan


def revision_instructions(plan, destination):
    if plan is None:
        return f'编辑 {destination}/draw.py，并在同目录生成可编辑的 figure.pptx。'
    start = (
        f'在空白工作目录 {destination} 新写 draw.py，执行整图重新设计。'
        if plan['route'] == 'redesign'
        else f'编辑 {destination}/draw.py，执行本轮局部样式修改。'
    )
    return (
        start + '在该目录生成单页可编辑 figure.pptx。逐项落地计划中 mode=change 的操作，保留原文的技术语义。'
        '按计划对照实际渲染，特别复核字体和箭头的画法。提交时逐项说明实现对象及证据。'
        '整图重新设计时不能靠调整旧坐标、字号或描边代替完整重做。\n【通过校验的绘图要求】\n'
        + json.dumps(plan, ensure_ascii=False)
    )
