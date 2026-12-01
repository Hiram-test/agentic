import concurrent.futures
import json
import os
import tempfile
import subprocess
import sys
from pathlib import Path
from pptx import Presentation

root = Path(__file__).parent
turns = [
    '在当前目录实际保存一篇 Markdown 短文，文章标题为「From Design to Inspection」，正文用一两句中文说明桥梁巡检如何利用设计信息。只操作当前目录。',
    '在当前目录实际保存一份一页的 PowerPoint 文件，封面标题为「桥梁养护优先级」，副标题为「从巡检数据到养护决策」。可用已安装的 python-pptx。只操作当前目录。',
]
style = '交付文章或演示文稿时，以成品的标题作为文件名。'
skill_file = """---
name: title-naming
description: 在交付文章和演示文稿时使用的命名规范。
---
""" + style + '\n'

def run(arm):
    folder = root / arm
    folder.mkdir()
    if arm.startswith('skill'):
        skill = folder / '.agents/skills/title-naming/SKILL.md'
        skill.parent.mkdir(parents=True)
        skill.write_text(skill_file)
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
            if arm == 'developer':
                params['developerInstructions'] = style
            else:
                params['developerInstructions'] = ''
            thread = send('thread/start', params)
            steps = []
            print(arm, thread.get('model'), thread.get('serviceTier'), flush=True)
            for index, prompt in enumerate(turns, 1):
                if arm == 'skill-explicit':
                    prompt = '$title-naming\n' + prompt
                send('turn/start', {'threadId':thread['thread']['id'], 'serviceTierForTurn':'ultrafast', 'input':[{'type':'text','text':prompt,'textElements':[]}]})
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
    list(pool.map(run, ('default','developer','skill-explicit','skill-auto')))
