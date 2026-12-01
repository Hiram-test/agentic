# agentic

## 科研作图、DSH 与 Codex

从 [科研作图工作档案](research/figure-workbench/README.md)可查维护版代码、历史实验、可编辑图稿、复现资料和逐文件清单。

| 任务 | 入口 |
| --- | --- |
| 用 DSH 调用 Codex，画主图并按样图审改 | [运行说明](skills/academic-figure-review/workflow/README.md) · [审改 Skill](skills/academic-figure-review/SKILL.md) |
| 查看 DSH 运行时改动和原生循环验证 | [源码改动与对照实验](skills/academic-figure-review/DSH-CHANGES.md) |
| 查看作图与稿件审改 Skill | [作图](skills/academic-figure-design/SKILL.md) · [接入 Codex](skills/dsh-codex-ultrafast/SKILL.md) · [Word 审改](skills/dsh-bridge-review-loop/SKILL.md) |
| 查看框架主图、对象表达和小示意 | [作图知识库 V4](release/figure-knowledge-base-v4/README.md) · [新增画法及原图](release/figure-knowledge-base-v4/SCHEMATIC-REFERENCES.md) |
| 查看历史结果、脚本及原件归属 | [实验索引](research/figure-workbench/README.md#实验与图件) · [逐文件清单](research/figure-workbench/INVENTORY.tsv) |

## 猫道静力复核

已核对的六工况 INP、配套对照表与计算结果统一放在 [猫道静力固定入口](source-inputs/catwalk-static-20260826/README.md)。后续复核请从此处读取，并核验 SHA256SUMS；不要混用 model 仓库旧版同名 INP。

程序发行附件见本仓库 Releases。

## 完整静力复核 Skill

[详细 Skill 与一键运行脚本](skills/catwalk-static-review/README.md)：含材料、初应力、Gmsh、荷载边界、求解、云图与 Word/PDF 报告生成；随包附原始报告PDF及已实跑的六工况示例。

## 英文 Skill 与 SCI 论文框架

[英文 Skill v1.3.0](skills/catwalk-static-review/SKILL.md) 已包含完整英文执行说明；工程报告保留原定中文字体与版式。

[论文工作目录](papers/agentic-fea-framework/README.md) 包含 FeaGPT 原文、五张图逐图学习、三张表与算法对应关系、英文 SCI 论文框架（Word/PDF/LaTeX），以及由六工况真实结果生成的四联对比图。

[读图与输入核对的三个英文版本](skills/catwalk-static-review/README.md#drawing-to-model-input-readback-v130)：按 6 个阶段、18 个操作、36 个细步骤组织，使用相同构件范围及 8 张固定输入表。
