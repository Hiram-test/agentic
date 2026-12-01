# 科研作图与 DSH 工作档案

本目录汇总 DSH 调用 Codex、Word 稿件审改、论文主图作图、图件审改与知识库调研。先用维护版入口启动新任务，再按实验和版本回看历史工作文件。

## 可运行入口

| 用途 | 入口 |
| --- | --- |
| 科研主图初稿、逐轮审改、视觉复验及续跑 | [DSH 作图工作流](../../skills/academic-figure-review/workflow/README.md) |
| DSH 源码改动、运行时插件与固定模型对照 | [DSH-CHANGES](../../skills/academic-figure-review/DSH-CHANGES.md) |
| 作图规则与最新版独立 Skill | [作图 Skill](../../skills/academic-figure-design/SKILL.md) |
| Codex 调用、授权接入与 Ultrafast 证据 | [接入 Skill](../../skills/dsh-codex-ultrafast/SKILL.md) |
| 用 Word 批注运行独立审阅及修改 | [稿件审改 Skill](../../skills/dsh-bridge-review-loop/SKILL.md) · [原型驱动](experiments/dsh-bridge-review-ultrafast/workflow) |
| 固定 DSH 安装版本 | [npm 清单和锁文件](runtime-environment/README.md) |
| 作图知识库、来源索引、合并 PDF | [V4 发布目录](../../release/figure-knowledge-base-v4/README.md) · [V4 补充生成源码](surveys/v4-schematic-survey/README.md) |

## 实验与图件

| 主题 | 工作文件 |
| --- | --- |
| Skill 读取、放置位置、重读与文件命名 | [Skill 读取实验](experiments/codex-skill-adherence) · [注入位置](experiments/codex-skill-position) · [重读](experiments/codex-skill-refresh) · [标题命名](experiments/codex-title-naming) |
| 原版对照与原生循环 | [原版 Codex / 原版 DSH / 带工作流 DSH](experiments/native-figure-control) · [构件病害对照图](experiments/native-figure-control/previews/Bridge%20Defect%20Localization%20Comparison.png) · [风致响应对照图](experiments/native-figure-control/previews/Bridge%20Wind%20Response%20Identification%20Comparison.png) · [原生循环复验](experiments/dsh-native-release-verify/README.md) |
| 分轮会话与审改交接 | [审改交接](experiments/dsh-figure-handoffs) · [三轮实验](experiments/dsh-figure-three-rounds) · [长循环实验](experiments/dsh-figure-ten-rounds) |
| 视觉质检、样式差异和实改 | [样式规划](experiments/dsh-style-planner-test) · [样式交接](experiments/dsh-style-handoff-test) · [按审查实改](experiments/dsh-style-real-revision) · [三个库外主题的复测](experiments/dsh-style-replication) |
| 布局、丰满度、对齐与并串行 | [通用桥梁架构](experiments/dsh-general-architecture) · [不同排布方案](experiments/dsh-architecture-design-variants) · [内容压缩测试](experiments/figure-compact-layout-smoke) |
| 自动找样图、锁定主样图和续跑 | [自动找图](experiments/dsh-autonomous-reference) · [检索控制组](experiments/figure-reference-discovery-smoke) · [首稿先学样图](experiments/figure-reference-first-smoke) · [交付及续跑固定模型测试](experiments/figure-full-submission-smoke) |
| 桥墩冲刷、箭头和框内小图 | [V4 冲刷框架首稿及修订](experiments/dsh-scour-v4) · [箭头修改稿](experiments/dsh-scour-v4/polish-arrows/refined) · [小图重做](experiments/dsh-icon-redraw) · [统一线重与配色](experiments/dsh-icon-style-redraw) · [全黑对照](experiments/dsh-scour-black-ink) · [独立排版源码和预览](working-files) |
| 全部实验 | [实验目录](experiments) · [逐文件盘点](INVENTORY.tsv) |

同一个实验中，`draw.py` 是绘图源文件，`figure.pptx` 是可编辑稿，`figure.png` 和 `figure.pdf` 是渲染稿。规划、审查和落实记录通常是 `style-plan.json`、`review.json`、`style-review.json` 及 `result.json`。各历史快照的命名存在差异，按盘点表可查到确切路径。曾以十轮为上限的实验保留实际完成轮次。模型请求和完成事件不能证明后端执行速度，档位证据及限制记录在 DSH-CHANGES。

用 [离线回归脚本](run-offline-smoke.sh)可以复现首稿、同回合审改、新会话复验及交付。固定回复只验证编排，真实图稿试验见上表。

历史脚本中保留当时的参数和输入约定，部分路径需要映射到自己的工作目录及合法取得的参照材料。新任务请从上面的可运行入口开始。Word 批注试验的原稿、逐字改稿和审阅会话保留在原工作环境，需要用自有稿件重跑。

## 知识库工作材料

- [V4](../../release/figure-knowledge-base-v4/README.md)是当前使用入口。原始知识库、解释与页码保留在发布目录，附可复现的主图小示意补充。
- [AI 会议论文参照库](libraries/AI会议论文主图参照库%20v1)保留对象选型、原图出处、取色数据、图谱生成代码和规则。
- [科研作图素材库 V1](libraries/科研作图素材库-v1)保留初版自绘 SVG、PPTX、PDF、索引和生成源码，供追溯画法演进。
- [科研作图素材库 V2](libraries/科研作图素材库-v2/README.md)记录从初版自绘样例转向论文实图采样的资料来源。
- [历轮调研](surveys)保留候选出处、采样数据、提取脚本和 V4 补充生成过程。引用文章时使用原作者和出版物所列出处。

## 归档清单与边界

[INVENTORY.tsv](INVENTORY.tsv)记录本次盘点的本地批次、原相对路径、发布状态、仓库路径、字节数和 SHA-256。 `archive` 为入库工作文件，`adapted` 为将入口改为仓库路径或修好引用后的版本，`covered-by-v4-release-or-source-index` 对应 V4 原件、可合并生成的文件或补充图的论文出处。

公共仓库中，第三方原图缓存和混合图板通过论文出处定位，稿件原件及改稿沿用原有访问范围，运行环境可按锁文件重建。登录和会话状态、原始事件流、第三方安装目录、渲染缓存及重复压缩容器依类别登记。实验和发行版均保留可用的结构化证据。仓库外的信息通过原始数据或合法取得的输入复现。

从任意目录运行本目录的 `python3 verify-inventory.py` 可核对随库文件的长度和 SHA-256。未发布 Word 文件的索引用同批次内的序号代替文件名。
