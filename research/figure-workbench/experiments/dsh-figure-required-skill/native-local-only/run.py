import json
import os
import subprocess
import tempfile
from pathlib import Path

dsh_home = Path(Path('/tmp/dsh-device-home').read_text().strip())
grant = json.loads((dsh_home / '.credentials.yaml').read_text())['records']['llm-pi-ai/openai-codex']['payload']

job = Path('/workspace/scratch/dsh-figure-required-skill.vOHT0S/native-local-only')
with tempfile.TemporaryDirectory() as directory:
    proc = subprocess.Popen(['codex', 'app-server'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=dict(os.environ, CODEX_HOME=directory))
    sequence = 0
    def receive():
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError('Codex app-server closed')
        return json.loads(line)
    def send(method, params, request=True):
        global sequence
        message = {'method': method, 'params': params}
        if request:
            sequence += 1
            message['id'] = sequence
        proc.stdin.write(json.dumps(message) + '\n')
        proc.stdin.flush()
        if request:
            while True:
                event = receive()
                if event.get('id') == sequence:
                    if 'error' in event:
                        raise RuntimeError(f"{method}: {event['error'].get('message')}")
                    return event['result']
    try:
        send('initialize', {'clientInfo': {'name': 'dsh_probe', 'version': '1.0'}, 'capabilities': {'experimentalApi': True}})
        send('initialized', {}, request=False)
        send('account/login/start', {'type': 'chatgptAuthTokens', 'accessToken': grant['access'], 'chatgptAccountId': grant['accountId']})
        catalog = send('model/list', {'limit': 100})
        for model in catalog['data']:
            if model.get('model') == 'gpt-6.2-sol':
                tiers = [tier['id'] for tier in model.get('serviceTiers', [])]
                print('Codex catalog:', model['model'], tiers, flush=True)
                if 'ultrafast' not in tiers:
                    raise RuntimeError('Codex catalog did not advertise Ultrafast for the model')
        thread = send('thread/start', {'model':'gpt-6.2-sol', 'serviceTier':'ultrafast', 'cwd':str(job), 'sandbox':'read-only', 'approvalPolicy':'never', 'ephemeral':True})
        print('Codex thread speed setting:',thread.get('serviceTier'),flush=True)
        send('turn/start', {'threadId':thread['thread']['id'], 'serviceTierForTurn':'ultrafast', 'input':[{'type':'text','text':(job/'task.txt').read_text(),'textElements':[]}]})
        while True:
            event=receive()
            method=event.get('method')
            params=event.get('params',{})
            if method == 'item/started':
                with (job/'codex-progress.log').open('a') as log:
                    print(params.get('item',{}).get('type'), file=log)
                    item = params.get('item', {})
                    if item.get('type') == 'imageView':
                        print('image path:', item.get('path', ''), file=log)
                    if item.get('type') == 'commandExecution':
                        print('review command:', item.get('command', ''), file=log)
            if method == 'item/completed' and params.get('item',{}).get('type')=='agentMessage':
                (job/'review.txt').write_text(params['item']['text'])
                print('Codex answer:',params['item']['text'],flush=True)
            if method == 'turn/completed':
                print('Codex turn:',params['turn']['status'],params['turn'].get('error'),flush=True)
                if params['turn']['status'] != 'completed':
                    raise SystemExit(1)
                break
    finally:
        proc.terminate()
        proc.wait(timeout=5)
