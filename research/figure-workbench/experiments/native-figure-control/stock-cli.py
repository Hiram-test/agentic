from pathlib import Path
import asyncio, json, os, secrets, socket, subprocess, sys, tempfile
import websockets
from websockets.exceptions import WebSocketException

root = Path(sys.argv[1])
work = root / ('cli-' + sys.argv[2])
grant = json.loads(Path('/tmp/dsh-device.hYFwht/.credentials.yaml').read_text())['records']['llm-pi-ai/openai-codex']['payload']
capability = secrets.token_urlsafe(32)
async def run():
    with tempfile.TemporaryDirectory(prefix='figure-stock-cli-') as local:
        token_path = Path(local)/'socket-capability'
        token_path.write_text(capability)
        token_path.chmod(0o600)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        url = f'ws://127.0.0.1:{port}'
        env = dict(os.environ, CODEX_HOME=local)
        with (work/'server-stderr.log').open('w') as serr:
            server = await asyncio.create_subprocess_exec('codex','app-server','--listen',url,
                '--ws-auth','capability-token','--ws-token-file',str(token_path),
                '-c','model="gpt-6.2-sol"','-c','service_tier="ultrafast"',
                '-c','sandbox_mode="workspace-write"','-c','approval_policy="never"',
                cwd=work, env=env, stdout=subprocess.DEVNULL, stderr=serr)
            try:
                for attempt in range(35):
                    try:
                        ws = await websockets.connect(url, additional_headers={'Authorization': 'Bearer ' + capability})
                        break
                    except (OSError, WebSocketException):
                        if server.returncode is not None or attempt == 34:
                            raise
                        await asyncio.sleep(0.2)
                async with ws:
                    async def rpc(req_id, method, params):
                        await ws.send(json.dumps(dict(id=req_id, method=method, params=params)))
                        while True:
                            event = json.loads(await ws.recv())
                            if event.get('id') == req_id:
                                if 'error' in event:
                                    raise RuntimeError(f'{method} failed')
                                return event['result']
                    await rpc(1,'initialize',{'clientInfo':{'name':'codex-cli-local-control','version':'1.0'},'capabilities':{'experimentalApi':True}})
                    await ws.send(json.dumps(dict(method='initialized',params={})))
                    await rpc(2,'account/login/start',{'type':'chatgptAuthTokens','accessToken':grant['access'],'chatgptAccountId':grant['accountId']})
                    info=await rpc(3,'account/read',{'refreshToken':False})
                    print('Local App Server authorization:', (info.get('account') or {}).get('type','unconfirmed'), flush=True)
                    images=[work/'references'/line for line in (work/'references'/'selected.txt').read_text().splitlines() if line]
                    args=['codex','exec','--remote',url,'--remote-auth-token-env','FIGURE_TEST_SOCKET_AUTH',
                          '--json','-o','cli-reply.txt']
                    with (root/'task.txt').open() as stdin, (work/'events.jsonl').open('w') as stdout, (work/'stderr.log').open('w') as stderr:
                        cli = await asyncio.create_subprocess_exec(*args,'-',cwd=work, env=dict(env, FIGURE_TEST_SOCKET_AUTH=capability),stdin=stdin,stdout=stdout,stderr=stderr)
                        try:
                            return await asyncio.wait_for(cli.wait(), 480)
                        finally:
                            if cli.returncode is None:
                                cli.terminate()
                                await cli.wait()
            finally:
                if server.returncode is None:
                    server.terminate()
                    await server.wait()
raise SystemExit(asyncio.run(run()))
