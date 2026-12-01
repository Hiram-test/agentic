import concurrent.futures
import json
import os
import tempfile
import subprocess
import sys
from pathlib import Path
from pptx import Presentation

root = Path(__file__).parent
history = Path('/workspace/scratch/dsh-figure-three-rounds.OPYSak')
import shutil

def run(arm):
    folder=root/arm
    folder.mkdir()
    for name in ('draw.py','figure.pptx','figure.png'):
        shutil.copyfile(history/'round-03'/name,folder/name)
    shutil.copyfile(root/'check.py',folder/'check.py')
    shutil.copyfile('/workspace/scratch/dsh-visual-evidence.HVuQ8W/reference.png',folder/'reference.png')
    turns=['只修图 (d) 底部 Revise geometry 标签和红色返工线互相贴近的问题。查看候选实图与样图，把复核意见落实到当前 draw.py 的具体对象。不要改其他内容或连线。只做一次局部编辑，再运行脚本，从 PPTX 导出 PDF 并交付可编辑 PPTX。输出位置均为当前目录。']
    if arm=='verified':
        turns[0]+='交付控制条件：渲染 PDF 上，Revise geometry 文本框底部到红色横线笔画上缘须有至少 1.0 mm 净距。实际检查命令为 python check.py figure.pdf 1.0。先定位现有坐标，再据此一次修改，最后执行检查；不以自述代替结果。'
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
                send('turn/start', {'threadId':thread['thread']['id'], 'serviceTierForTurn':'ultrafast', 'input':[{'type':'text','text':prompt,'textElements':[]},{'type':'localImage','path':str(folder/'figure.png')},{'type':'localImage','path':str(folder/'reference.png')}]})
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
                files = sorted(path.name for path in folder.iterdir())
                steps.append({'turn':index,'status':turn['status'],'error':turn.get('error'),'files':files,'operations':operations})
                (root / (arm + '.json')).write_text(json.dumps(steps,ensure_ascii=False,indent=2)+'\n')
                print(arm,index,turn['status'],list(files),turn.get('error'),flush=True)
                if turn['status'] != 'completed':
                    break
        finally:
            process.terminate()
            process.wait(timeout=5)

with concurrent.futures.ThreadPoolExecutor() as pool:
    list(pool.map(run, ('normal','verified')))
