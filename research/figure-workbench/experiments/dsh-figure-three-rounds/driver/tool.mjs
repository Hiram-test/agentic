import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { defineTool } from '/workspace/deepseek-harness/node_modules/@deepseek-ai/dsh-tools/lib/index.js';

export const name = 'figure-three-rounds';
export const inject = ['tools'];
export function apply(ctx) {
  const driver = fileURLToPath(new URL('./figure_loop.py', import.meta.url));
  let run;
  ctx.tools.register(defineTool({
    name: 'run_figure_review_loop',
    description: 'Run the user-requested three rounds of review and editing of the manuscript figure, with one fresh official Codex session per round. Each session performs review and then one edit before handing off.',
    parameters: {},
    timeoutMs: 720000,
    output: {schema: {type: 'string'}, render: (_args, value) => [{type: 'text', text: value}]},
    execute() {
      run ??= promisify(execFile)('python', [driver], {timeout: 710000, maxBuffer: 262144})
        .then(({stdout}) => stdout.trim());
      return run;
    }
  }));
}
