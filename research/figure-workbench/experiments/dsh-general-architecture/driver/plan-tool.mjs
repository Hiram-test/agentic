import { execFile } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

export const name = 'figure-needs-scan';
const run = promisify(execFile);
async function* response(text) {
  yield {type:'block-start',index:0,blockType:'text'};
  yield {type:'text-delta',index:0,text};
  yield {type:'block-end',index:0,block:{type:'text',text}};
  yield {type:'finish',reason:{kind:'stop'}};
}
export function apply(ctx) {
  const receipts = new Map();
  const driver = fileURLToPath(new URL('./plan.py',import.meta.url));
  ctx.on('agent/pre-step', async ({agent,signal},next) => {
    if (!receipts.has(agent.session.id)) {
      try {
        await run('python',[driver],{timeout:690000,maxBuffer:524288,signal});
        const result=JSON.parse(await readFile(new URL('../manuscript-plan/figure-plan.json',import.meta.url),'utf8'));
        receipts.set(agent.session.id,JSON.stringify({first_figure:result.first_figure, findings:result.findings.length}));
      } catch (error) {
        throw new Error((error.stderr || error.message).trim());
      }
    }
    return next();
  });
  ctx.on('llm/stream',(options,next) => receipts.has(options.sessionId)?response(receipts.get(options.sessionId)):next());
  ctx.on('agent/turn-stopping',({agent})=>{receipts.delete(agent.session.id);});
}
