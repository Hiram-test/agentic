import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { defineTool } from '/workspace/deepseek-harness/node_modules/@deepseek-ai/dsh-tools/lib/index.js';

export const name = 'figure-ten-rounds';
export const inject = ['tools'];
export function apply(ctx) {
  const driver = fileURLToPath(new URL('./fresh.py', import.meta.url));
  let run;
  ctx.tools.register(defineTool({
    name: 'review_current_figure',
    description: 'Run one fresh Codex App Server session to review the supplied figure.',
    parameters: {},
    timeoutMs: 185000,
    output: {schema: {type: 'string'}, render: (_args, value) => [{type: 'text', text: value}]},
    execute() {
      run ??= promisify(execFile)('python', [driver], {timeout: 180000, maxBuffer: 262144})
        .then(({stdout}) => stdout.trim());
      return run;
    }
  }));
}
