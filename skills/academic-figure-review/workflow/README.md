# 运行科研图仿图工作流

DSH 从 headless profile 加载本目录的插件，插件调用 Python 驱动。驱动通过本机 Codex App Server 完成图件规划、初稿、样图对照、修改和复验。每轮审查与修改共用线程，下一轮另开线程。最终输出可编辑 PPTX、PDF、PNG 和证据报告。

## 环境

需要 Node、DeepSeek Harness、Codex CLI、Python 3、LibreOffice 的 soffice、Poppler 的 pdftoppm 和 flock。安装 Python 依赖后，用 Codex CLI 正常登录当前账号。已有 DSH 配置时沿用其 DSH_HOME 和默认 provider 授权。App Server 复用现有 Codex 登录。需要指定独立 Codex 登录目录时设置 FIGURE_CODEX_HOME。

    python3 -m pip install -r requirements.txt
    codex login status

支持 App Server 的 thread/start.developerInstructions 以及线程和回合级档位设置。默认模型 gpt-6.2-sol，默认档位 ultrafast。模型或账户需要使用其他设置时，用 FIGURE_MODEL 和 FIGURE_SERVICE_TIER 指定已获支持的值。程序验证 App Server 是否接受所请求档位。

默认 `FIGURE_CODEX_AUTH=codex`，使用 Codex CLI 的现有登录。若已经在 DSH 中登录了 OpenAI Codex provider，也可设置 `FIGURE_CODEX_AUTH=dsh`。驱动通过 App Server 的外部认证接口复用该 DSH 登录。按需用绝对路径设置 `DSH_HOME`。App Server 使用临时 Codex 目录，不会覆写默认 Codex 登录。登录失效时先在 DSH 中更新现有授权，再续跑。此方式已用 DSH 0.2.2-rc.5 的凭据存储验证。

    FIGURE_CODEX_AUTH=dsh bash run.sh /absolute/path/to/input /absolute/path/to/new-run

## 准备输入

在同一输入目录放置以下材料：

- manuscript.txt。带段号的纯文本正文。编号样式为 «1. 段落»，供主题和图引引用。
- figure-brief.txt。可选，记录图件职责和用户要求。
- SKILL.md。可选。自定义版需包含「作图前」和「交付前验收」两节。自定义版可增加「按样图设计整图」一节，使该节在首稿、重画规划和改图时优先送入。缺省用随包的 figure-design-skill.md。
- references/样式说明.md。写明每幅样图的用途及出处，能定位时记录分区、串并行关系、汇合点和输出组织。
- references/参考图/。存放至少两张可实际比较的 PNG。若使用嵌套知识库，可改用 references/selected.txt，每行写相对于 references 的一个图片路径，允许 # 注释。驱动会把明确选择的图片作为实际附件发给初稿和审查会话。

初稿和重画前先定主样图、整图构图及模块画法。先核对正文关系与布局小样，再细化颜色、框体、字体、线型和内部图形。复验使用同一张主样图检查落图后的位置和效果。默认使用已经准备好的实际图片。选题阶段按正文的分区及串并行关系，记录主样图文件名和结构匹配依据，并将同一张图交给绘制和整图风格复验。

### 让 DSH 自主找样图

使用完整 V4 时，按 [V4 发布说明](../../../release/figure-knowledge-base-v4/README.md)生成合并 PDF，将 PDF 放在 `FIGURE_REFERENCE_LIBRARY` 指向的知识库目录下。选样时先打开知识库相关章节和原图。

将用户知识库和作图参照库置于 DSH 可读的本地目录，设置 `FIGURE_REFERENCE_LIBRARY`。输入仍需正文和样式说明，可以省去预选的图片和名单。DSH 先从正文提取框架结构，再让模型在挂载的知识库中查找并打开实图。会话有可用的论文搜索时也可补充。程序从运行目录的 `reference-discovery/` 读取模型写出的实图、名单、出处和结构匹配依据，随后锁定同一主样图贯穿首稿和审改。

    FIGURE_REFERENCE_LIBRARY=/absolute/path/to/knowledge-base \
      bash run.sh /absolute/path/to/input /absolute/path/to/new-run

脚本通过本地挂载接入知识库。模型可使用会话已有的搜索工具；脚本本身不建立外部知识库或检索服务连接。使用自主找图模式续跑时须保持 `FIGURE_REFERENCE_LIBRARY` 设置与首跑一致。

## 运行与结果

    bash run.sh /absolute/path/to/input /absolute/path/to/new-run

第二个路径的父目录须存在。每次使用新的输出目录。DSH 可执行文件不在 PATH 时，设置 DSH_BIN 为绝对路径。虚拟环境中的 Python 可通过 FIGURE_PYTHON 指定。FIGURE_SCAN=0 跳过独立全稿图件扫描。FIGURE_MAX_REVISIONS 默认 2，设为 0 则只生成和审查首稿。FIGURE_TIMEOUT_SECONDS 默认 900。日志为 dsh.out、dsh.stderr 与 events.jsonl。

result.json 保存最终状态和产物目录。通过验收的文件放在 final/，未达标的放在 candidate/。审查目录保留报告、对照截图及改图方案，可查清哪些问题已落实。原始输入复制到单次运行目录。可发布的历史成图、结构化审查结果和代码快照见[科研作图工作档案](../../../research/figure-workbench/README.md)。原稿及私人会话保留在工作环境。

## 中断后续跑

从最后一份完整渲染的草稿开始复验。上次未完成的审查目录留存在 `audit-*-interrupted-*/`。如在渲染首稿前中断，续跑复用可读取且校验通过的选图和选题记录，再完成首稿。输入、模型、档位、扫描与最大改稿轮数要与首次运行一致。可提高超时或切换有效的授权方式。

    FIGURE_CODEX_AUTH=dsh FIGURE_MAX_REVISIONS=1 FIGURE_TIMEOUT_SECONDS=1200 \
      bash run.sh --resume /absolute/path/to/new-run

示例假定首跑选择了最多改稿一轮。完成包内的 `style-plan.json` 保留改稿实际使用的计划，方便与新会话的 `style-review.json` 对照。

如需测试同一份 Skill 在标准 DSH 下的效果，见[原版对照说明](comparison/README.md)。

[科研图审改 Skill](../SKILL.md) · [DSH 接入与原生循环实验](../DSH-CHANGES.md)
