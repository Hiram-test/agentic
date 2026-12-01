import json
from pathlib import Path
import re

from run import ROOT, TEXT, note, session

def make_plan():
    folder=ROOT/'manuscript-plan'
    folder.mkdir(exist_ok=True)
    result_path=folder/'figure-plan.json'
    paragraphs={}
    for line in TEXT.splitlines():
        match=re.match(r'^(\d+)\. (.+)$',line)
        if not match:
            continue
        index=int(match[1])
        text=match[2]
        if re.match(r'^(?:Figure|Fig\.|Table)\s*\d+\b',text,re.I):
            continue
        text=re.sub(r'\bFigure\s+\d+\s+shows\s+[^.]+\.(?=\s|$)','',text,flags=re.I).strip()
        if text:
            paragraphs[index]=text
    source='\n'.join(f'{index}. {text}' for index,text in paragraphs.items())
    if not result_path.exists():
        with session(folder) as turn:
            turn('figure-needs',
                 '你是评估稿件表达的论文编辑。自主判断哪里真正需要图及每幅图应画什么。先判断每段到底要让读者理解什么关系，以及现有正文难以说明什么，然后比较做图、做表、保持文字，允许没有任何主图。不要为每节机械分配图。对通用概念/架构图，先抽出可跨案例复用的机制，案例只用于验证覆盖范围。点名一个具体项目的技术对象只在确需案例图、且稿件有依据、对主论点有独立说明价值时安排。只有可观察或可引用的事实可入图。给出一份专门避免“把案例合集当成框架”的拒绝条件。正文的旧图号、旧图注已从本次扫描材料去除，按正文独立判断。只写当前目录的 figure-plan.json。JSON 使用 {"findings":[{"after_paragraph":整数,"evidence_paragraphs":[整数],"decision":"figure|table|text","reader_question":"...","gap":"...","what_to_show":"...","why_other_format":"...","acceptance":"..."}],"first_figure":某个 findings 中 decision=figure 的 after_paragraph 整数或 null}。候选中包含至少一个有依据的非图选择（如果确有此类候选）。中文解释。\n\n'+source)
    data=json.loads(result_path.read_text())
    findings=data['findings']
    if not isinstance(findings,list):
        raise ValueError('Invalid findings')
    for row in findings:
        if row['after_paragraph'] not in paragraphs or row['decision'] not in ('figure','table','text'):
            raise ValueError('Invalid placement or decision')
        if not row['evidence_paragraphs'] or not set(row['evidence_paragraphs'])<=paragraphs.keys():
            raise ValueError('Missing paragraph evidence')
        if not all(isinstance(row[key],str) and row[key].strip() for key in ('reader_question','gap','what_to_show','why_other_format','acceptance')):
            raise ValueError('Missing figure decision evidence')
    first=data['first_figure']
    if first is not None and not any(row['after_paragraph']==first and row['decision']=='figure' for row in findings):
        raise ValueError('Invalid selected figure')
    return data

if __name__=='__main__':
    data=make_plan()
    note(stage='manuscript-plan',first_figure=data['first_figure'],findings=len(data['findings']))
