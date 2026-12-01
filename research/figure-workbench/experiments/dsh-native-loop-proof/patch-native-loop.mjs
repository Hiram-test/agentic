import { registerHooks } from 'node:module';

const target = '/@deepseek-ai/dsh-agent-loop/lib/index.js';
const original = 'if (turnEnds && this.inbox.nextStep.length === 0) {';
const extraStep = 'if (phase.step === 1 && turnEnds?.kind === "completed" && this.inbox.nextStep.length === 0) this.inject(createUserMessage({ content: [{ type: "text", text: "NATIVE_LOOP_CONTROLLER_SECOND_STEP" }], source: { kind: "local-loop-proof", form: "instructions" } }));';

registerHooks({
  load(url, context, nextLoad) {
    const result = nextLoad(url, context);
    if (!url.endsWith(target)) return result;
    const source = result.source.toString();
    if (source.split(original).length !== 2) throw new Error('DSH loop patch anchor must match exactly once');
    console.error('Loaded isolated native DSH loop patch');
    return {...result, source: source.replace(original, extraStep + '\n' + original)};
  }
});
