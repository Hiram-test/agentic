import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { defineTool } from '/workspace/deepseek-harness/node_modules/@deepseek-ai/dsh-tools/lib/index.js';

export const name = 'codex-ultrafast-bridge-edit';
export const inject = ['tools'];
export function apply(ctx) {
  const probe = fileURLToPath(new URL('./edit.py', import.meta.url));
  let run;
  ctx.tools.register(defineTool({
    name: 'edit_bridge_manuscript',
    description: 'Use official Codex App Server with GPT-6.2 Sol Ultrafast to edit the provided Word manuscript and produce both requested output files.',
    parameters: {},
    timeoutMs: 610000,
    output: {schema: {type: 'string'}, render: (_args, value) => [{type: 'text', text: value}]},
    execute() {
      run ??= promisify(execFile)('python', [probe], {timeout: 600000, maxBuffer: 65536})
        .then(({stdout}) => {
          console.error(stdout.trim());
          return stdout.trim();
        });
      return run;
    }
  }));
}
