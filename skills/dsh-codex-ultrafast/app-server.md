# App Server 调用顺序

对 `codex app-server` 的 stdin 逐行发送 JSON，每个请求携带唯一的 `id`，按 `id` 匹配结果。服务端通知与响应会交错，需保留 `item/completed` 和 `turn/completed` 通知。任何请求返回 `error` 时停止并报告。以下参数名以该次测试使用的本机协议为准。

| 顺序 | 方法 | 参数和检查 |
| --- | --- | --- |
| 1 | `initialize` | 提供 `clientInfo`，设置 `capabilities.experimentalApi` 为 `true`。 |
| 2 | `initialized` | 客户端通知，不带 `id`。 |
| 3 | `account/login/start` | `type: chatgptAuthTokens`。从本地 DSH OAuth grant 取 `access` 和 `accountId`，映射为 `accessToken` 和 `chatgptAccountId`。 |
| 4 | `model/list` | 找 `gpt-6.2-sol`，读取 `serviceTiers`。发现分页时继续读取，直到找到模型或没有下一页。 |
| 5 | `thread/start` | `model: gpt-6.2-sol`、`serviceTier: ultrafast`、`sandbox: read-only`、`approvalPolicy: never`、`ephemeral: true`。用独立临时工作目录作 `cwd`。保存 thread ID 和返回的档位。 |
| 6 | `turn/start` | 传 `threadId`、`serviceTierForTurn: ultrafast` 和 `input: [{type: text, text: "Reply exactly CODEX_UF_OK. Do not use tools.", textElements: []}]`。 |
| 7 | `item/completed`、`turn/completed` | 从 `agentMessage` 项取得回复，从回合完成通知核对状态。完成后关闭 App Server。 |

使用新的私有 `CODEX_HOME` 运行探针，避免影响当前 Codex 登录。App Server 外部账号授权和 `codex login --with-access-token` 接受的凭据类型不同。此次把 DSH 的 OAuth token 交给 CLI 登录时，CLI 因令牌格式不符而拒绝。使用上表的 App Server 接口成功。

把固定探针改成正式工具前，为用户任务定义明确的输入范围、超时和 Codex 权限。保持令牌及原始认证消息在客户端内部，向 DSH 仅返回必要的运行结果。
