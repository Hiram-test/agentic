from contextlib import contextmanager
import json, os, subprocess, sys, tempfile
from pathlib import Path
MODEL = 'gpt-6.2-sol'
TIER = 'ultrafast'

def note(**entry):
    print(json.dumps(entry, ensure_ascii=False), flush=True)

@contextmanager
def session(cwd, developer_instructions=None):
    home=Path(os.environ['DSH_HOME'])
    grant=json.loads((home/'.credentials.yaml').read_text())['records']['llm-pi-ai/openai-codex']['payload']
    with tempfile.TemporaryDirectory(prefix='dsh-redesign-codex-') as local:
        proc=subprocess.Popen(['codex','app-server'],cwd=cwd,env=dict(os.environ,CODEX_HOME=local),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
        sequence=0

        def send(data):
            proc.stdin.write(json.dumps(data,ensure_ascii=False)+'\n')
            proc.stdin.flush()

        def receive():
            line=proc.stdout.readline()
            if not line:
                raise RuntimeError('Codex App Server closed')
            return json.loads(line)

        def rpc(method,params):
            nonlocal sequence
            sequence+=1
            send({'id':sequence,'method':method,'params':params})
            while True:
                event=receive()
                if event.get('id')==sequence:
                    if 'error' in event:
                        raise RuntimeError(f'{method}: {event["error"]}')
                    return event['result']

        try:
            rpc('initialize',{'clientInfo':{'name':'codex-cli-local-control','version':'1.0'},'capabilities':{'experimentalApi':True}})
            send({'method':'initialized','params':{}})
            rpc('account/login/start',{'type':'chatgptAuthTokens','accessToken':grant['access'],'chatgptAccountId':grant['accountId']})
            params={'model':MODEL,'serviceTier':TIER,'cwd':str(cwd),'sandbox':'workspace-write','approvalPolicy':'never','ephemeral':True}
            if developer_instructions:
                params['developerInstructions'] = developer_instructions
            thread=rpc('thread/start',params)
            if thread.get('serviceTier')!=TIER:
                raise RuntimeError(f'Thread did not accept speed setting: {thread.get("serviceTier")}')
            thread_id=thread['thread']['id']

            def turn(stage,prompt,images=()):
                section=None
                if section:
                    excerpt=skill_section(section)
                    prompt=f'【优先执行的 Skill 段落：{section}】\n{excerpt}\n\n{prompt}'
                    note(stage=stage,skill_section=section,skill_sha256=digest(INPUT/'SKILL.md'))
                note(stage=stage,status='started',model=MODEL,tier=TIER,thread=thread_id)
                items=[{'type':'text','text':prompt,'textElements':[]}]
                items.extend({'type':'localImage','path':str(image)} for image in images)
                rpc('turn/start',{'threadId':thread_id,'serviceTierForTurn':TIER,'input':items})
                messages=[]
                while True:
                    event=receive()
                    method=event.get('method')
                    params=event.get('params',{})
                    if 'id' in event and method:
                        send({'id':event['id'],'error':{'code':-32601,'message':'Unavailable in this run'}})
                    if method=='item/completed':
                        item=params.get('item',{})
                        if item.get('type')=='agentMessage':
                            messages.append(item.get('text',''))
                        if item.get('type')=='commandExecution':
                            note(stage=stage,command=item.get('command'),exit_code=item.get('exitCode'))
                    if method=='turn/completed':
                        result=params['turn']
                        note(stage=stage,status=result['status'],thread=thread_id)
                        (cwd/f'{stage}-reply.txt').write_text('\n\n'.join(messages))
                        if result['status']!='completed':
                            raise RuntimeError(f'{stage} failed: {result.get("error")}')
                        return
            yield turn
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

if __name__ == '__main__':
    work=Path(sys.argv[1]).resolve()
    references=work/'references'
    images=[references / name.strip() for name in (references/'selected.txt').read_text().splitlines() if name.strip()]
    with session(work) as turn:
        turn('native', (work.parent/'task.txt').read_text(), images)
