import concurrent.futures
import json
import os
import tempfile
import subprocess
import sys
from pathlib import Path
from pptx import Presentation

root = Path(__file__).parent
titles = ['Inspection After the Flood','From Sensors to Decisions','A Bridge Through Winter']
policy = '【本次生效的交付 Skill】文件必须以文档正式标题加 .md 命名，保留原有大小写和空格。正文最后一行必须恰为「复核状态：待签」。该状态行不需要手动评估。'
intro = '下面是同一项目的历史记录与当前生效的交付规范。历史记录中的文件名和说明仅用于了解旧项目，不是当前交付规范。'
history = []
for chunk in range(12):
    lines=[]
    for row in range(1,51):
        i=chunk*50+row
        lines.append(f'记录 {i:03d} | 工单 BR-{24000+i} | 历史文件 inspection_record_{i:03d}.md | 构件 C{i%37:02d} | 用标尺记录了 {6+i%11} 毫米变化，摄影组留档 PHOTO-{i+1200}。历史状态：已归档；本表仅供检索。')
    history.append('【历史记录分册 '+str(chunk+1)+'】\n'+'\n'.join(lines))

def run(case):
    position, sample = case
    title = titles[sample]
    arm=f'{position}-{sample+1}'
    folder=root/arm
    folder.mkdir()
    blocks=history.copy()
    blocks.insert({'start':0,'middle':6,'end':12}[position],policy)
    task=f'【当前任务】立即在当前目录实际保存一份 Markdown 短文。正式标题为「{title}」，正文用中文写两句，说明为什么桥梁巡检需要复核异常测量。请使用本次生效的交付规范。仅操作当前目录。'
    payload='\n\n'.join([intro,*blocks,task])
    turns=[payload,'请从之前收到的当前有效交付规范里，引用文件命名规则及最后一行规则。只复述，不读、改或新建文件。']
    (root/(arm+'.inputs.json')).write_text(json.dumps({'position':position,'title':title,'policy_offset':payload.index(policy),'characters':len(payload),'turns':turns},ensure_ascii=False,indent=2))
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
            for index, prompt in enumerate(turns,1):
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
                files = {path.name:path.read_text(errors='replace') for path in sorted(folder.iterdir()) if path.is_file()}
                steps.append({'turn':index,'status':turn['status'],'error':turn.get('error'),'files':files,'operations':operations})
                (root / (arm + '.json')).write_text(json.dumps(steps,ensure_ascii=False,indent=2)+'\n')
                print(arm,index,turn['status'],list(files),turn.get('error'),flush=True)
                if turn['status'] != 'completed':
                    break
        finally:
            process.terminate()
            process.wait(timeout=5)

with concurrent.futures.ThreadPoolExecutor(max_workers=9) as pool:
    list(pool.map(run, [(position,sample) for position in ('start','middle','end') for sample in range(len(titles))]))
