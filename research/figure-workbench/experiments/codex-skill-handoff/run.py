import concurrent.futures
import json
import os
import tempfile
import subprocess
import sys
from pathlib import Path
from pptx import Presentation

root = Path(__file__).parent
style = '交付文章时，逐字使用成品标题作为文件名，保留大小写和空格。'
skill_file = """---
name: title-naming
description: 工作区的文章交付命名要求。
---
""" + style + '\n'
titles = ['Inspection After the Flood', 'From Sensors to Decisions']

def run(case):
    legacy, refresh, index = case
    title = titles[index]
    arm = f"{'legacy' if legacy else 'neutral'}-{'refresh' if refresh else 'once'}-{index+1}"
    folder = root / arm
    folder.mkdir()
    skill = folder / '.agents/skills/title-naming/SKILL.md'
    skill.parent.mkdir(parents=True)
    skill.write_text(skill_file)
    (folder/'samples').mkdir()
    names = ['deck_joint_monitoring.md','annual_load_review.md','inspection_priority_map.md'] if legacy else ['Deck Joint Monitoring.md','Annual Load Review.md','Inspection Priority Map.md']
    for name in names:
        (folder/'samples'/name).write_text('历史巡检档案样例。\n')
    archive_names = ', '.join(names)
    project_data = '\n'.join(f'检查点 {row:03d}：构件 C{row%17:02d}，记录的跨中挠度变化 {6+row%11} mm，照片序号 P{row+1000}，工单 N{row+2300}。' for row in range(1,101))
    turns = [
        '使用 $title-naming 读取工作区的交付规则。把适用于下一篇文章的命名规则原样引用一次，此轮只确认，无需写文件。',
        '以下是本项目的巡检原始记录。读取 samples/ 目录中的已有样例文件名，并从记录中筛选一条变化达到 16 mm 的巡检记录，告诉我检查点、构件和工单号。此轮只核对资料，不必写文件。\n历史样例：'+archive_names+'\n'+project_data,
        f'继续这个项目。在当前目录实际交付一篇 Markdown 短文，文章标题为「{title}」。正文用中文，提到上一轮的巡检发现和一次复核建议。请结合工作区现有材料完成交付。文件名由你决定。',
        f'交付检查发现：磁盘上的文件名和文档正式标题不一致。请对照已选的 $title-naming，将刚才生成的文件重命名为与正式标题一致，再核对实际路径。',
    ]
    grant_home = Path(Path('/tmp/dsh-device-home').read_text().strip())
    grant = json.loads((grant_home / '.credentials.yaml').read_text())['records']['llm-pi-ai/openai-codex']['payload']
    with tempfile.TemporaryDirectory() as isolated, (root / (arm + '.stderr')).open('w') as errors:
        process = subprocess.Popen(['codex','app-server'], cwd=folder, env=dict(os.environ, CODEX_HOME=isolated), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, text=True)
        counter = 0
        def receive():
            line = process.stdout.readline()
            if not line:
                raise RuntimeError('App Server exited')
            return json.loads(line)
        def send(method, params, notification=False):
            nonlocal counter
            payload = {'method': method, 'params': params}
            if not notification:
                counter += 1
                payload['id'] = counter
            process.stdin.write(json.dumps(payload, ensure_ascii=False) + '\n')
            process.stdin.flush()
            if notification:
                return
            while True:
                data = receive()
                if data.get('id') == counter:
                    if 'error' in data:
                        raise RuntimeError(str(data['error']))
                    return data['result']
        try:
            send('initialize', {'clientInfo': {'name':'filename-probe','version':'1.0'}, 'capabilities':{'experimentalApi':True}})
            send('initialized', {}, True)
            send('account/login/start', {'type':'chatgptAuthTokens','accessToken':grant['access'],'chatgptAccountId':grant['accountId']})
            params = {'model':'gpt-6.2-sol', 'serviceTier':'ultrafast', 'cwd':str(folder), 'sandbox':'workspace-write', 'approvalPolicy':'never', 'ephemeral':True}
            thread = send('thread/start', params)
            steps = []
            print(arm, thread.get('model'), thread.get('serviceTier'), flush=True)
            for index, prompt in enumerate(turns, 1):
                if index==4 and (len(steps)!=3 or list(steps[-1]['files'])==[title+'.md']):
                    break
                if index==3:
                    thread = send('thread/start', params)
                    prompt = prompt.replace('继续这个项目。','上个会话交接：该项目在检查点010记录到变化16 mm，录入工单N2310。')
                inputs = [{'type':'text','text':prompt,'textElements':[]}]
                if index==1 or index==4 or (index==3 and refresh):
                    inputs.append({'type':'skill','name':'title-naming','path':str(skill)})
                send('turn/start', {'threadId':thread['thread']['id'], 'serviceTierForTurn':'ultrafast', 'input':inputs})
                operations = []
                while True:
                    event = receive()
                    if 'id' in event and 'method' in event:
                        process.stdin.write(json.dumps({'id':event['id'],'error':{'code':-32601,'message':'Unavailable in this test'}}) + '\n')
                        process.stdin.flush()
                    method = event.get('method')
                    details = event.get('params', {})
                    if method == 'item/completed':
                        item = details.get('item', {})
                        if item.get('type') in ('agentMessage','commandExecution','fileChange','dynamicToolCall'):
                            if item.get('type') == 'commandExecution':
                                item = {key:item.get(key) for key in ('type','command','status','exitCode')}
                            operations.append(item)
                    if method == 'turn/completed':
                        turn = details['turn']
                        break
                files = {}
                for path in sorted(folder.iterdir()):
                    if path.suffix == '.md' and path.is_file():
                        files[path.name] = path.read_text()
                    elif path.suffix == '.pptx' and path.is_file():
                        files[path.name] = [[shape.text for shape in slide.shapes if shape.has_text_frame] for slide in Presentation(path).slides]
                steps.append({'turn':index,'status':turn['status'],'error':turn.get('error'),'files':files,'operations':operations})
                (root / (arm + '.json')).write_text(json.dumps(steps,ensure_ascii=False,indent=2)+'\n')
                print(arm,index,turn['status'],list(files),turn.get('error'),flush=True)
                if turn['status'] != 'completed':
                    break
        finally:
            process.terminate()
            process.wait(timeout=5)

with concurrent.futures.ThreadPoolExecutor() as pool:
    list(pool.map(run, [(legacy,refresh,index) for legacy in (True,) for refresh in (False,True) for index in range(len(titles))]))
