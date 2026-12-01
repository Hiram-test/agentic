import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

export const name = 'required-figure-skill';
const run = promisify(execFile);

export function apply(ctx) {
  const validated = new WeakSet();
  const driver = fileURLToPath(new URL('./gate.py', import.meta.url));
  ctx.on('agent/pre-step', async ({agent, signal}, next) => {
    if (!validated.has(agent)) {
      try {
        const result = await run('python', [driver], {timeout: 160000, signal, maxBuffer: 65536});
        console.error(result.stdout.trim());
      } catch (error) {
        throw new Error((error.stderr || error.message).trim());
      }
      validated.add(agent);
    }
    return next();
  });
  ctx.on('agent/turn-stopping', ({agent}) => {
    if (!validated.has(agent)) throw new Error('Required Skill review was not validated.');
  });
}
