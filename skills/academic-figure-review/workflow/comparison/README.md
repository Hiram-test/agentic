# 原版 DSH 对照

同一份正文、任务、Skill 和样图分别交给原版 DSH 和审改工作流。两组各用独立目录。把这份配置放在原版 DSH 的命令行上时，只会启用现有 OpenAI Codex provider 登录，声明模型和输入类型，并选定模型。它没有审改插件。实测使用 npm 的 DSH 0.2.2-rc.5，原版 DSH 的实际服务档位未核实。

把 `manuscript.txt`、`figure-brief.txt`、`SKILL.md` 和 `references/` 放入原版组的运行目录。`SKILL.md` 可从 [随包的作图 Skill](../figure-design-skill.md) 复制。用同一套文件作为增强组的输入。

    comparison=/absolute/path/to/workflow/comparison
    cd /absolute/path/to/stock-input
    dsh headless --patch "$comparison/stock-dsh.patch.yml" --json - < "$comparison/task.txt" > stock-events.jsonl

增强组运行方式见[工作流说明](../README.md)。查看原版成图时，区分同一会话完成的自审和新会话独立复验。原版输出可能自行决定图宽。如需更严格的对照，在两组的共同任务说明中指定相同图宽、使用相同首稿和样图，并把最终渲染交给同一套独立审查流程。
