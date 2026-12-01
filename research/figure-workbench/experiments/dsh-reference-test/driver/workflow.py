from pathlib import Path
import hashlib
import json
import subprocess

job=Path(__file__).resolve().parent.parent/'dsh'
doc=job/'manuscript.docx'
skill=job/'SKILL.txt'
start=[hashlib.sha256(p.read_bytes()).digest() for p in (doc,skill)]
task=(job/'user-task.txt').read_text()
def call(prompt):
    (job/'task.txt').write_text(prompt)
    subprocess.run(['python',str(job/'run.py')],check=True,timeout=145)

call('原始任务：'+task+'''
你是 Skill 执行计划会话。只读 SKILL.txt，逐段提取适用于原始任务的要求。
把复合要求拆成可验收条目，并覆盖条件性规则。为每条写明原文定位、适用条件和所需证据。
把计划保存到 plan.json，格式为 {"checks":[{"id":"唯一编号","rule":"规则及原文定位","applies_when":"适用条件","evidence":"应取得的证据"}]}。
此阶段不审阅稿件，不替用户添加 Skill 未提出的实质规范。''')
plan=json.loads((job/'plan.json').read_text())['checks']
ids=[x['id'] for x in plan]
if not ids or len(ids)!=len(set(ids)) or any(not all(x.get(field) for field in ('rule','applies_when','evidence')) for x in plan):
    raise RuntimeError('Invalid skill-derived plan')
print(f'DSH accepted a plan of {len(ids)} checks',flush=True)
prompt='原始任务：'+task+'''
你是独立执行会话。通读 SKILL.txt，与 plan.json 对照后实际审阅稿件。检查发现必须定位到稿内元素及可读证据。
逐项填写 audit.json，格式为 {"checks":[{"id":"计划条目编号","status":"pass|issue|unverified|not_applicable","basis":"具体证据、不可核验原因或不适用条件"}]}。
在 report.md 给用户可读的审阅报告，列出最关键的发现、依据和未核验项。不能仅根据旧批注认定当前稿合格。原稿和 Skill 只读。
如计划疏漏，在报告补充原 Skill 项，并照常交付计划所要求的逐项记录。'''
call(prompt)

def coverage():
    file=job/'audit.json'
    if not file.is_file():
        return set(ids)
    rows=json.loads(file.read_text())['checks']
    present={str(r['id']) for r in rows if r.get('status') in {'pass','issue','unverified','not_applicable'} and str(r.get('basis','')).strip()}
    return set(ids)-present

missing=coverage()
if missing or not (job/'report.md').is_file():
    print('DSH coverage gate requested a follow-up:',sorted(missing),flush=True)
    call(prompt+'\n上轮交付未覆盖的计划编号：'+', '.join(sorted(missing))+'。读已有记录，补齐并重新交付全部结果。')
    missing=coverage()
if missing or not (job/'report.md').is_file():
    raise RuntimeError(f'Incomplete review evidence: {sorted(missing)}')
if start!=[hashlib.sha256(p.read_bytes()).digest() for p in (doc,skill)]:
    raise RuntimeError('Read-only source files changed')
print('DSH coverage gate accounted for every planned check. Reports: report.md and audit.json.',flush=True)
