"""Assess the whole figure and turn a style mismatch into a drawing plan."""

import json

from PIL import Image

DIMENSIONS = ('color', 'frames', 'typography', 'arrows', 'internal_graphics')
VERDICTS = {'pass', 'local', 'redesign', 'unverified'}

AUDIT_INSTRUCTIONS = (
    '先独立判断整图视觉风格，依据 Skill 的样图标准。对照同宽整图，判断配色、框形及描边、字形与字重、'
    '箭头的图形语言、内部元素画法如何共同形成整图观感。逐项引用两图可定位的证据，再给整图判定。'
    '差距如果来自多项共同的画法，修好间距、对齐或尺寸之后仍然存在，判 redesign（整图重新设计）；'
    '仅有局部差异且其余整图风格已符合样图标准时判 local；整体已达标判 pass；证据不足判 unverified。'
    '允许保留有技术依据的差异，分别写明依据及保留这些差异后整图为何仍能达标。不得以基础格式合规替代整图判断。'
    '只写 style-review.json，字段 reference（所选样图原文件名）、verdict、overall（整图证据和裁定理由）、'
    'dimensions（以下五个键各含 candidate、reference、difference 三个非空字符串）：'
    + ', '.join(DIMENSIONS)
)

PLAN_INSTRUCTIONS = (
    '你的整图风格判定已进入整图重新设计路径。先拟定可执行的设计方案，下一回合在同一会话实现。'
    '从判定所用的样图提取可迁移的整图视觉规则，为当前图设计互相协调的配色、框体、字重、箭头和框内元素。'
    '同时给出整图构图与视觉主次、正文支持且必须保留的工程关系、同宽复验方法。'
    '对确有理由继承的做法，指出它在新方案中如何发挥作用。'
    '只写 style-plan.json，字段 composition、technical_invariants、verification 均为非空字符串，'
    'dimensions 包含以下五个键且每个值为非空字符串：' + ', '.join(DIMENSIONS)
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


def assess_style(turn, candidate, refs, audit, material):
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
            _validate_text_fields(report['dimensions'][dimension], ('candidate', 'reference', 'difference'))

    prompt = (
        AUDIT_INSTRUCTIONS + '\n首图是待审图，后续每张左侧为待审图，右侧为对应样图。对应顺序：'
        + '、'.join(ref.name for ref in refs) + '\n' + material
    )
    return _read_report(turn, 'whole-style-review', prompt, [candidate, *pairs],
                        audit / 'style-review.json', validate)


def prepare_revision(turn, style, candidate, refs, audit, material):
    if style['verdict'] != 'redesign':
        return None
    selected = next(ref for ref in refs if ref.name == style['reference'])

    def validate(plan):
        _validate_text_fields(plan, ('composition', 'technical_invariants', 'verification'))
        _validate_text_fields(plan['dimensions'], DIMENSIONS)

    return _read_report(
        turn, 'whole-style-plan',
        PLAN_INSTRUCTIONS + '\n【你的整图风格判定】\n' + json.dumps(style, ensure_ascii=False) + material,
        [candidate, selected], audit / 'style-plan.json', validate,
    )


def revision_instructions(plan, destination):
    if plan is None:
        return f'编辑 {destination}/draw.py，并在同目录生成可编辑的 figure.pptx。'
    return (
        f'在空白工作目录 {destination} 新写 draw.py 并生成单页可编辑 figure.pptx。'
        '执行整图重新设计方案。以正文和样图提炼的视觉规则建立新构图与图形系统，'
        '可以复用有技术依据的对象，不能用调整旧版坐标、字号或描边代替整图重新设计。'
        'PPT 使用原生可编辑对象。渲染后按方案逐项复验。\n【通过校验的重新设计方案】\n'
        + json.dumps(plan, ensure_ascii=False)
    )
