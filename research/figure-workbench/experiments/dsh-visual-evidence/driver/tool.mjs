import { execFile } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

export const name = 'required-figure-skill';
const run = promisify(execFile);

async function* verifiedOutput(text) {
  yield {type: 'block-start', index: 0, blockType: 'text'};
  yield {type: 'text-delta', index: 0, text};
  yield {type: 'block-end', index: 0, block: {type: 'text', text}};
  yield {type: 'finish', reason: {kind: 'stop'}};
}

export function apply(ctx) {
  const receipts = new Map();
  const driver = fileURLToPath(new URL('./gate.py', import.meta.url));
  ctx.on('agent/pre-step', async ({agent, signal}, next) => {
    const id = agent.session.id;
    if (!receipts.has(id)) {
      try {
        const result = await run('python', [driver], {timeout: 160000, signal, maxBuffer: 65536});
        console.error(result.stdout.trim());
        const file = resolve('validated-review.json');
        const checked = JSON.parse(await readFile(file, 'utf8'));
        receipts.set(id, `验收报告已完成。图件判定：${checked.overall}。逐项证据见 review.md。`);
      } catch (error) {
        throw new Error((error.stderr || error.message).trim());
      }
    }
    return next();
  });
  ctx.on('llm/stream', (options, next) => {
    const receipt = receipts.get(options.sessionId);
    return receipt === undefined ? next() : verifiedOutput(receipt);
  });
  ctx.on('agent/turn-stopping', ({agent}) => {
    if (!receipts.delete(agent.session.id)) throw new Error('Required Skill review was not validated.');
  });
}
