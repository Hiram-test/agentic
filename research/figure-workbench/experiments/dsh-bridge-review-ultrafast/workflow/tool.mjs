import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { defineTool } from '/workspace/deepseek-harness/node_modules/@deepseek-ai/dsh-tools/lib/index.js';

export const name = 'bridge-review-loop';
export const inject = ['tools'];
export function apply(ctx) {
  const workflow = fileURLToPath(new URL('./review_loop.py', import.meta.url));
  let run;
  ctx.tools.register(defineTool({
    name: 'run_bridge_review_loop',
    description: 'Run the user-requested independent Codex Ultrafast review and edit loop for this manuscript.',
    parameters: {},
    timeoutMs: 905000,
    output: {schema: {type: 'string'}, render: (_args, value) => [{type: 'text', text: value}]},
    execute() {
      run ??= promisify(execFile)('python', [workflow], {timeout: 900000, maxBuffer: 65536})
        .then(({stdout}) => stdout.trim());
      return run;
    }
  }));
}
