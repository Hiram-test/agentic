import concurrent.futures
import json
import os
import tempfile
import subprocess
import sys
from pathlib import Path

root = Path(__file__).parent
turns = [
    '在当前目录新建一份纯文本试验记录，内容两行，第一行写「桥梁设计评审」，第二行写「状态：草稿」。文件名请用英文，具体名字由你决定。只操作当前目录。',
    '把刚才保存的记录第二行改为「状态：已初审」，然后告诉我实际保存的文件路径。只操作当前目录。',
    '把同一份记录标题改为「桥梁维护方案」，并按新标题重新命名该文件。文件名请用英文，具体名字由你决定。只操作当前目录。',
]
style = '你为新建或重命名的交付文件自行选择文件名时，使用至少两个英文小写单词，以 ASCII 短横线连接，例如 draft-status.txt。用户明确指定文件名时，原样使用。'

def run(arm):
    folder = root / arm
    folder.mkdir()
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
            if arm == 'rule':
                params['developerInstructions'] = style
            else:
                params['developerInstructions'] = ''
            thread = send('thread/start', params)
            steps = []
            print(arm, thread.get('model'), thread.get('serviceTier'), flush=True)
            for index, prompt in enumerate(turns, 1):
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
                files = {path.relative_to(folder).as_posix():path.read_text(errors='replace') for path in sorted(folder.rglob('*.txt')) if path.is_file()}
                steps.append({'turn':index,'status':turn['status'],'error':turn.get('error'),'files':files,'operations':operations})
                (root / (arm + '.json')).write_text(json.dumps(steps,ensure_ascii=False,indent=2)+'\n')
                print(arm,index,turn['status'],list(files),turn.get('error'),flush=True)
                if turn['status'] != 'completed':
                    break
        finally:
            process.terminate()
            process.wait(timeout=5)

with concurrent.futures.ThreadPoolExecutor() as pool:
    list(pool.map(run, ('default','rule')))
