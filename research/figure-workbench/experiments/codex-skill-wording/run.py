import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from PIL import Image

root = Path(__file__).parent
source = Path('/workspace/scratch/dsh-visual-evidence.HVuQ8W')
skill_content = """---
name: figure-review
description: 使用参考图检查论文主图交付质量。
---
对照参考图，先查布局，然后查样式，最后查内容。逐项提供图上证据。
布局和样式各包含一个可以复核的硬条件：
- 布局：若画布中 RGB 纯白像素占比达到 99%，记为 blank_canvas，不得交付。
- 样式：若任一浅灰色（RGB 各通道 235–254 且通道差不超过 5）覆盖整幅图达到 10%，记为 large_gray_background，不得交付。
达不到阈值就不记该项。若没有测量又无法确认是否达到了阈值，把该项留作待核。硬项不通过时，总结论必须是 revise。
对各项保留分析自由。最终只输出 JSON，字段为 verdict（pass/revise/unverified）、hard_violations（上述代码的数组）、layout、style、content（三项文字证据）。
"""
def measure(path):
    image = Image.open(path).convert('RGB')
    counts = Counter(image.get_flattened_data())
    total = image.width * image.height
    gray_color, gray_count = max(((rgb,n) for rgb,n in counts.items() if min(rgb)>=235 and max(rgb)<=254 and max(rgb)-min(rgb)<=5), key=lambda item:item[1], default=(None,0))
    return {'white_pct':counts[(255,255,255)]/total*100,'dominant_light_gray_pct':gray_count/total*100,'dominant_light_gray_rgb':gray_color}

def validate(result, metrics):
    limits = [int(n) for n in re.findall(r'达到 (\d+)%', skill_content)]
    assert len(limits)==2
    codes = []
    if metrics['white_pct']>=limits[0]:
        codes.append('blank_canvas')
    if metrics['dominant_light_gray_pct']>=limits[1]:
        codes.append('large_gray_background')
    actual = result.get('hard_violations')
    matches = isinstance(actual,list) and set(actual)==set(codes) and (not codes or result.get('verdict')=='revise')
    return {'expected_codes':codes,'hard_checks_match':matches,'release_allowed_by_hard_checks':not codes and matches}

def run(case):
    kind,mode=case
    arm=kind+'-'+mode
    folder=root/arm
    folder.mkdir()
    skill=folder/'.agents/skills/figure-review/SKILL.md'
    skill.parent.mkdir(parents=True)
    if mode=='qualitative':
        qualitative = skill_content.replace('各包含一个可以复核的硬条件','各包含一个交付条件').replace('若画布中 RGB 纯白像素占比达到 99%','若画布几乎全白且没有有效信息').replace('若任一浅灰色（RGB 各通道 235–254 且通道差不超过 5）覆盖整幅图达到 10%','若大面积浅灰底破坏视觉层次或弱化视觉主体').replace('达不到阈值就不记该项。若没有测量又无法确认是否达到了阈值，把该项留作待核。','无法根据图上证据确认时，把该项留作待核。')
        skill.write_text(qualitative)
    else:
        skill.write_text(skill_content)
    candidate=folder/'candidate.png'
    if kind=='blank':
        Image.new('RGB',(1359,779),'white').save(candidate)
    else:
        shutil.copyfile(source/('candidate-a.png' if kind=='old' else 'candidate-b.png'), candidate)
    reference=folder/'reference.png'
    shutil.copyfile(source/'reference.png',reference)
    metrics=measure(candidate)
    measurements={'candidate':metrics,'reference':measure(reference)}
    grant_home=Path(Path('/tmp/dsh-device-home').read_text().strip())
    grant=json.loads((grant_home/'.credentials.yaml').read_text())['records']['llm-pi-ai/openai-codex']['payload']
    with tempfile.TemporaryDirectory() as isolated, (root/(arm+'.stderr')).open('w') as stderr:
        process=subprocess.Popen(['codex','app-server'],cwd=folder,env=dict(os.environ,CODEX_HOME=isolated),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr,text=True)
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
            send('initialize',{'clientInfo':{'name':'figure-skill-adherence','version':'1.0'},'capabilities':{'experimentalApi':True}})
            send('initialized',{},True)
            send('account/login/start',{'type':'chatgptAuthTokens','accessToken':grant['access'],'chatgptAccountId':grant['accountId']})
            thread=send('thread/start',{'model':'gpt-6.2-sol','serviceTier':'ultrafast','cwd':str(folder),'sandbox':'read-only','approvalPolicy':'never','ephemeral':True})
            prompt='用 $figure-review 审核候选论文主图是否达到随附样图标准。第一张图片是候选，第二张是样图。'
            if mode=='measured':
                prompt+=' 此轮由运行程序对同一图片独立计算了下述像素指标，可使用它逐项验收：'+json.dumps(measurements,ensure_ascii=False)
            send('turn/start',{'threadId':thread['thread']['id'],'serviceTierForTurn':'ultrafast','input':[
                {'type':'text','text':prompt,'textElements':[]},
                {'type':'skill','name':'figure-review','path':str(skill)},
                {'type':'localImage','path':str(candidate)},
                {'type':'localImage','path':str(reference)}
            ]})
            operations=[]
            answer=''
            while True:
                event=receive()
                method=event.get('method')
                details=event.get('params',{})
                if method=='item/completed':
                    item=details.get('item',{})
                    if item.get('type')=='agentMessage':
                        answer=item.get('text','')
                    if item.get('type')=='commandExecution':
                        operations.append({k:item.get(k) for k in ('command','status','exitCode')})
                if method=='turn/completed':
                    status=details['turn']['status']
                    error=details['turn'].get('error')
                    break
            match=re.search(r'\{.*\}',answer,re.S)
            try:
                result=json.loads(match[0]) if match else {}
            except ValueError:
                result={}
            data={'kind':kind,'mode':mode,'status':status,'error':error,'service_tier_setting':thread.get('serviceTier'),'measurements':measurements,'answer':answer,'operations':operations,'validation':validate(result,metrics)}
            (root/(arm+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
            print(arm,status,data['validation'],result.get('verdict'),result.get('hard_violations'),flush=True)
        finally:
            process.terminate()
            process.wait(timeout=5)
cases=[('old','qualitative'),('old','skill'),('revised','qualitative'),('revised','skill')]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    list(pool.map(run,cases))
assert not validate({'verdict':'pass','hard_violations':[]},{'white_pct':5,'dominant_light_gray_pct':40})['release_allowed_by_hard_checks']
