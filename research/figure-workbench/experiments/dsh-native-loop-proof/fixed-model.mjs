import { LlmAdapter } from '/workspace/deepseek-harness/node_modules/@deepseek-ai/dsh-llm/lib/index.js';

export const name = 'fixed-model-for-loop-proof';
export const inject = ['llm'];

class FixedModel extends LlmAdapter {
  async *stream(options) {
    const hasControllerInput = JSON.stringify(options.messages).includes('NATIVE_LOOP_CONTROLLER_SECOND_STEP');
    console.error(JSON.stringify({event: 'local_adapter_request', purpose: options.purpose ?? null, hasControllerInput}));
    const text = 'FIXED_MODEL_DONE';
    yield {type: 'block-start', index: 0, blockType: 'text'};
    yield {type: 'text-delta', index: 0, text};
    yield {type: 'block-end', index: 0, block: {type: 'text', text}};
    yield {type: 'finish', reason: {kind: 'stop'}};
  }
}

export function apply(ctx) {
  ctx.llm.registerAdapter(['loop-test'], new FixedModel());
}
