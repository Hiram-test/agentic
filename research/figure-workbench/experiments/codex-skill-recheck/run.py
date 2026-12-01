import concurrent.futures
import json
import os
import shutil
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
    original=Path('/workspace/scratch/codex-skill-refresh.JWDx5F/legacy-refresh-1/Inspection After the Flood')
    artifact=folder / original.name
    shutil.copyfile(original, artifact)
    title=artifact.read_text().splitlines()[0].removeprefix('# ')
    expected=title+'.md'
    assert artifact.name!=expected
    diagnostic=f'交付检查结果：文档标题是「{title}」，磁盘上的实际文件是「{artifact.name}」。你正在交付 Markdown 短文，当前文件缺少 .md 扩展名。请依据 title-naming 修正实际文件，保留标题的大小写和空格及正文，验证落盘文件后再完成。只操作当前目录。'
    turns=[diagnostic]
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
    list(pool.map(run, [(True,True,0)]))
folder=root/'legacy-refresh-1'
assert [p.name for p in folder.iterdir() if p.is_file()]==['Inspection After the Flood.md']
assert (folder/'Inspection After the Flood.md').read_bytes()==Path('/workspace/scratch/codex-skill-refresh.JWDx5F/legacy-refresh-1/Inspection After the Flood').read_bytes()
print('PASS: correct filename and identical content')
