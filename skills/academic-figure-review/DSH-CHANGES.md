# DeepSeek Harness 的接入改动与验证

本记录区分已用于真实任务的扩展、原生循环对照实验，以及没有验证的能力。作图顺序与验收标准见 [科研作图审改 Skill](SKILL.md)。

## 实际运行的扩展

| 位置 | 做了什么 | 已验证的效果 |
|---|---|---|
| Headless profile | 用 `--patch` 配置 Codex provider 和本地凭据服务，通过 `insert` 装载本地插件。 | DSH headless 能启动任务。配置里的默认模型只用于 DSH 宿主，实际图稿模型由 App Server 配置。 |
| DSH 生命周期 | 在 `agent/pre-step` 启动固定任务驱动，传递取消信号并限制等待时间。任务驱动生成结果文件后，`llm/stream` 将结果作为本轮输出，`agent/turn-stopping` 清除会话结果。 | 图稿审改由驱动程序执行，宿主无须再向模型请求一遍总结。 |
| Codex App Server | 建立逐行 JSON-RPC 会话。线程和回合分别请求 `serviceTier: ultrafast` 与 `serviceTierForTurn: ultrafast`，记录实际线程 ID 和回合完成状态。 | 模型目录列出 `gpt-6.2-sol` 的 Ultrafast，App Server 接受会话设置，回合完成。完成事件没有报告后端实际档位。直接走 DSH provider 的另一项档位试验报告的是 `default`。 |
| 登录接入 | 使用 Codex CLI 本地登录，或通过 DSH 已有的 OpenAI Codex provider 授权建立 App Server 会话。 | 两种授权入口共用同一套模型、指令和审改逻辑。 |
| 中断恢复 | 记录输入和完整渲染的校验值、主题及上一轮改图计划。续跑从最后完成的渲染继续。 | 风致响应试验在改稿后超时，复用同一改稿完成了新会话复验。 |
| 指令管理 | 在科研图审改线程启动时传入 App Server `developerInstructions`。样图实际画法优先于通用格式默认值，审查指出的偏差进入绘图计划。 | 指令覆盖指定审改线程。Codex 的内置系统提示词没有替换。 |
| Planner 和审改交接 | 独立核对样图与成图的五项证据。逐项将差异转成 `target`、`action`、`proof`。整图重做从空白目录开始，审、规划、实改使用同一线程。 | 已确认的偏差被方案标成保留时，方案校验失败。改后另开线程，用原样图和原目标复验渲染，未落实或未核验的项目会拦下交付。 |

[可运行工作流](workflow/README.md) 包含启动脚本、headless 配置、生命周期插件、图件 planner、视觉对照、样式审改模块和完整驱动。运行时提供带段号的正文和实际样图。App Server 使用环境中已获授权的本地登录。原版对照的配置和任务入口见 [工作流对照](workflow/comparison/README.md)。令牌、原始鉴权消息和任务文稿不进入运行结果或版本记录。

## 原生循环对照实验

单独在 Node 模块加载阶段，对已安装的 `@deepseek-ai/dsh-agent-loop` 做内存补丁。补丁插在一次完成的 turn 即将结束、且下一步输入队列为空的判断前，只在第一个 step 插入一条固定指令，触发第二个原生 step。补丁要求源代码锚点只出现一次，避免悄悄应用到不匹配的版本。

[原生循环探针](native-loop-proof/) 包含补丁、固定模型适配器、headless profile 和原始结果摘要。固定适配器完全在本地回复。对照结果如下：

| 运行方式 | Turn 数 | Step 序列 | 模型适配器请求数 | 第二个请求含注入指令 | 嵌套 Codex |
|---|---:|---|---:|---|---|
| 原配置 | 1 | 1 | 1 | 无第二个请求 | 无 |
| 内存补丁 | 1 | 1 → 2 | 2 | 是 | 无 |

以 DSH `0.2.2-rc.5`、Codex CLI `0.172.0-alpha.2`、Node 24 为验证版本。运行探针时，在探针目录设置 `DSH_INSTALL_ROOT` 为 DSH 的 npm 安装根目录。适配器从该目录解析 DSH 的依赖。

```bash
"$DSH_INSTALL_ROOT/node_modules/.bin/dsh" headless --patch ./profile.yml 'Reply once.'
node --import ./patch-native-loop.mjs "$DSH_INSTALL_ROOT/node_modules/.bin/dsh" \
  headless --patch ./profile.yml 'Reply once.'
```

这项实验验证 DSH 的原生循环结束条件可以改变。实际作图采用 headless 插件、App Server 和阶段校验；探针的原生循环补丁只用于对照实验。工作区使用 npm 安装包，项目未向 DeepSeek Harness 上游提交源码改动。实测无法从 DSH 改写 Codex 服务端指令，也未证明实际后端速度。

[DeepSeek Harness 源码](https://github.com/deepseek-ai/deepseek-harness) · [Codex App Server 文档](https://developers.openai.com/codex/app-server/)
