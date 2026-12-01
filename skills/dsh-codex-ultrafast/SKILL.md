---
name: dsh-codex-ultrafast
description: 在工作区安装 DeepSeek Harness，用同一个 ChatGPT 账号完成设备授权，让 DSH agent 调用官方 Codex App Server，并验证 GPT-6.2 Sol 的 Ultrafast 设置。适用于 DSH 登录、一次性 headless 请求和速度档排查。
---

# 用 DSH 调用 Codex Ultrafast

依次完成下面各步。已有可用授权时，从第三步开始。默认先跑固定探针，只发送 `Reply exactly CODEX_UF_OK. Do not use tools.`。

## 第一步：安装并核对版本

在 Linux 工作区检查 `node --version`、`codex --version` 和 `python3 --version`。已验证的组合是 Node 24、DSH `0.2.2-rc.5`、Codex CLI `0.172.0-alpha.2`。DSH 的可执行命令是 `dsh`。

```bash
npm install --prefix /workspace/deepseek-harness --no-audit --no-fund @deepseek-ai/dsh@0.2.2-rc.5
/workspace/deepseek-harness/node_modules/.bin/dsh --version
```

使用不同 Codex 版本时，先用 `codex app-server generate-json-schema --out <临时目录>` 核对本机协议，尤其是 `LoginAccountParams`、`ModelListResponse` 和 `TurnStartParams`。

## 第二步：用同一个 ChatGPT 账号授权

优先使用该环境已经为 DSH 保存的授权。需要首次登录时，从 DSH 的 `OpenAI Codex` 提供方发起设备码流程。浏览器从任意设备打开 OpenAI 的验证页。用户亲自选择账号、填写设备码并同意授权。设备码有效期以运行时显示为准。

支持无桌面环境时，可以用 DSH 安装中 pi-ai 的 `openaiCodexOAuth.login` 发起设备流程。登录交互的 `prompt` 返回 `device_code`，`notify` 只显示设备码、验证网址和有效期。将返回的 OAuth grant 写到该环境私有的 `DSH_HOME/.credentials.yaml`。该版本用 `version: 1`、`records`、`llm-pi-ai/openai-codex`、`kind: grant` 和 `payload` 表示记录。现有文件优先通过 DSH 凭据服务更新。新建文件时限制为当前用户可读写，目录也只允许当前用户访问。令牌留在本地进程和凭据存储中。

Node 的 `fetch` 如果报 `fetch failed`，而同环境能通过代理连接 OpenAI，就用当前 Node 支持的 `--use-env-proxy` 或 `NODE_USE_ENV_PROXY=1` 重试。授权只提供模型访问，任务所需的资料文件需要另外在工作区提供。

## 第三步：先验证 DSH 自己能发一条请求

将以下内容存成一个独立的 `headless.patch.yml`。按实际环境设置 `DSH_HOME`。把 `--patch` 放在 profile 名后、headless 专用参数前。

```yaml
- id: credentials
  disabled: false
  config:
    watch: false
- id: llm-pi-ai
  config:
    providers:
      openai-codex: {}
- id: agent-default-model
  config:
    provider: openai-codex
    model: gpt-5.6-luna
```

```bash
timeout 30s /workspace/deepseek-harness/node_modules/.bin/dsh headless --patch ./headless.patch.yml '只回复 DSH_OK。无需调用工具。'
```

若看到 `Provider is not configured`，核对 `DSH_HOME`、记录名和 headless 的 `credentials` 插件是否启用。本次测试中，DSH 输出结果后有时仍需靠超时结束。记录模型输出和进程退出状态。

## 第四步：让 DSH agent 把任务交给官方 Codex

让 DSH 加载一个用途明确的工具，工具在宿主进程中通过标准输入输出启动 `codex app-server`，并用 JSON-RPC 发送请求。可参考同目录的 [App Server 调用顺序](app-server.md)。传入最少的任务内容。首次测试使用 固定探针，限制调用次数和运行时间。Codex 使用只读沙箱和独立的临时工作目录。

工具用 Node 的 `execFile` 启动固定程序，从文件或内部凭据服务读取已有授权。API 凭据只经 stdin 交给 App Server。DSH agent 只看模型目录、档位设置、回复和任务状态。将插件以一个临时 `insert` patch 加到 headless profile，再让 DSH agent 调用一次工具。逐项核对实际工具输出。此次用通用 shell 工具试跑时，隔离环境缺少可写临时目录或看不到脚本，固定用途的 DSH 插件成功。

## 第五步：核对 Ultrafast 触发结果

1. 看 `model/list` 是否给 `gpt-6.2-sol` 列出 `serviceTiers[].id = ultrafast`。没有该项时，记录账号目录结果并检查套餐和工作区权限。
2. 设置 `thread/start.serviceTier = ultrafast`，核对返回的配置。发起新回合时指定 `turn/start.serviceTierForTurn = ultrafast`，避免继承其他回合的档位。
3. 核对 `turn/completed` 的状态和实际回复。本次 DSH 调用中，目录列出 Ultrafast，会话设置返回 `ultrafast`，任务完成并回复 `CODEX_UF_OK`。
4. 如果需要确认后端实际速度，找响应中的实际 `service_tier` 证据。当前 App Server 完成事件没有这个字段，所以本次验证到的是设置生效于会话且任务完成。DSH 直接调用模型时，临时加入 `service_tier: ultrafast`，但服务端报告 `default`。那个测试和 App Server 测试分别记录。

[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) · [Codex App Server](https://developers.openai.com/codex/app-server/) · [OpenAI Ultrafast](https://developers.openai.com/api/docs/guides/ultrafast-mode) · [ChatGPT 速度档](https://learn.chatgpt.com/docs/agent-configuration/speed)
