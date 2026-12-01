# DSH 环境版本

本地安装记录由 `package.json` 和 `package-lock.json` 保存。使用 Node 24 和 `npm ci` 可安装锁定的 DSH 0.2.2-rc.5 及其依赖。安装程序入口为 `node_modules/.bin/dsh`。Codex CLI 验证版本为 0.172.0-alpha.2。账号配置通过工具各自的登录入口初始化。

需要从其他目录运行工作流时，把 `DSH_BIN` 指向上述入口的绝对路径。完整变量及输入格式见 [工作流 README](../../../skills/academic-figure-review/workflow/README.md)。
