import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { defineTool } from '/workspace/deepseek-harness/node_modules/@deepseek-ai/dsh-tools/lib/index.js';

export const name = 'codex-ultrafast-probe';
export const inject = ['tools'];
export function apply(ctx) {
  const probe = fileURLToPath(new URL('./probe.py', import.meta.url));
  let run;
  ctx.tools.register(defineTool({
    name: 'test_codex_ultrafast',
    description: 'Run the user-requested fixed GPT-6.2 Sol Ultrafast test using official Codex app-server.',
    parameters: {},
    output: {schema: {type: 'string'}, render: (_args, value) => [{type: 'text', text: value}]},
    execute() {
      run ??= promisify(execFile)('python', [probe], {timeout: 24000, maxBuffer: 8192})
        .then(({stdout}) => {
          console.error(stdout.trim());
          return stdout.trim();
        });
      return run;
    }
  }));
}
