# 本轮实测的任务、提示词和最终图注

任务描述和固定提示来自本地实测输入与驱动源码。源码动态拼接的内容以下用【运行时填入…】标记。此处不复录重复发送的整份正文、Skill 及样图说明。

## 原版 DSH、原生 Codex CLI 的任务入口

请读取当前目录的 SKILL.md，并按它完成 figure-brief.txt 中的论文框架主图任务。正文在 manuscript.txt，指定样图及说明在 references/，顺序见 references/selected.txt。只在当前工作目录内生成文件。

## Bridge Defect Localization

### 两组共用的任务原文

做一张英文论文 Framework 主图，主题是构件级病害定位。核心是同一局部的图像与病害掩膜对应、构件位置对应，两条证据合起来形成挂到构件的病害记录。可自绘少量对象来说明关系，示意必须清楚，不声称真实检测结果。样式对照要落实到色彩角色、配图组织、文字、流程箭头及视角对应。成图保持 PowerPoint 原生可编辑。

### 送入模型的正文

1. This conceptual framework links a suspected defect in an inspection image to a bridge component. The image branch generates a defect mask and retains the original image location. A contextual branch uses a registered component model or component regions to identify candidate members for that same view.
2. The mask is associated with the component only after checking their spatial overlap in the shared view or reference frame. Ambiguous associations are routed to manual review. Verified records link a component ID, a defect location and the source image.
3. Outputs in the figure are schematic. Any illustrative inspection scene, mask or model is a self-drawn explanation, not measured detection evidence. There are no performance or dimension claims.

### 增强版改稿图注

Conceptual framework for component-level bridge defect localization. The image branch generates a defect mask while preserving its location in the source image. The contextual branch identifies candidate components for the same view using a registered component model or component regions. A spatial overlap check in a shared view or reference frame supports the association. Verified associations are recorded with the component ID, defect location and source image, and ambiguous associations are routed to manual review. All views, masks and records are schematic illustrations.

## Bridge Wind Response Identification

### 两组共用的任务原文

做一张英文论文 Framework 主图，题材是桥梁风致响应识别。围绕风和桥面响应两路同步观测如何合到可核对的识别结果，不扩成实验对象图或性能图。样图只迁移表达方法，具象对象根据本任务决定，示意信号或结构不写虚构的定量结果。配色、端口、箭头与文字层次需有实际样图依据。风是变量时可以直接用文字和符号。成图保持 PowerPoint 原生可编辑。

### 送入模型的正文

1. This conceptual framework concerns wind-induced bridge-response identification. Synchronized wind measurements provide wind speed and direction. Deck acceleration recordings measure structural response. These are different streams, time-aligned on shared observation windows.
2. Windows are screened for missing or misaligned measurements. A wind-conditioned representation groups observations by relevant wind conditions while the response branch extracts spectral and cross-sensor features. The merged evidence supports identification of dominant response frequencies and spatial response patterns. Comparison across wind-condition groups helps separate plausible wind-associated patterns from ambiguous windows. Association is not presented as causal proof.
3. The outputs are an interpretable response pattern and a review flag for insufficient evidence. No field measurements, bridge dimensions, accuracy or empirical thresholds are provided. Any signals, bridge geometry or pattern used for explanation are schematic.

### 增强版改稿图注

Framework for identifying wind-associated bridge response patterns. Wind speed and direction and deck acceleration are aligned on shared observation windows, which are screened for missing or misaligned measurements. Wind-condition groups and spectral and cross-sensor response features are brought together for comparison across wind conditions. This comparison helps distinguish plausible wind-associated patterns from ambiguous windows and supports interpretation of dominant response frequencies and spatial response patterns. A review flag marks insufficient evidence. The framework assesses association, and all graphical representations are schematic.

## 增强版另加的固定指令

### 额外开发者指令

科研图稿应采用选定样图的视觉语言，包括字体角色和箭头画法。以样图实图的可见做法为依据，格式默认值用于样图没有给出依据的细节。审查发现的偏差必须进入改图方案；改后依据成图与源件证据逐项验收。保留视觉差异须有具体工程语义或出版要求。

### 整图风格验收

先独立判断整图视觉风格，依据 Skill 的样图标准。对照同宽整图，判断配色、框形及描边、字形与字重、箭头的图形语言、内部元素画法如何共同形成整图观感。逐项引用两图可定位的证据，再给整图判定。差距如果来自多项共同的画法，修好间距、对齐或尺寸之后仍然存在，判 redesign（整图重新设计）；仅有局部差异且其余整图风格已符合样图标准时判 local；整体已达标判 pass；证据不足判 unverified。允许保留有技术依据的差异，分别写明依据及保留这些差异后整图为何仍能达标。不得以基础格式合规替代整图判断。字体核对标题、模块标签、操作标签的字形、字号比例、字重及位置。箭头核对主线、次线、反馈的箭身、箭头形状、线宽、线型及实际接入位置。任何一项明确未达到样图标准时，整图不允许为 pass。只写 style-review.json，字段 reference（所选样图原文件名）、verdict、overall（整图证据和裁定理由）、dimensions（以下五个键各含 candidate、reference、difference 三个非空字符串及 status（match|mismatch|unverified））：【运行时填入 ', '.join(DIMENSIONS)】

### 把审查意见写成改图方案

先把审查意见转换成绘图要求，下一回合同一会话逐条执行。从判定所用的样图提取可迁移的整图视觉规则，为当前图设计互相协调的配色、框体、字重、箭头和框内元素。同时给出整图构图与视觉主次、正文支持且必须保留的工程关系、同宽复验方法。对确有理由继承的做法，指出它在新方案中如何发挥作用。只写 style-plan.json，字段 composition、technical_invariants、verification 均为非空字符串，dimensions 包含以下五个键，每项为对象。字段 target 指样图部位与要复用的具体画法；action 指待改对象与绘图操作；proof 指渲染后可定位的复验证据，三项均为非空字符串。每项 mode 为 change 或 retain。字体须规定各角色的字体、字重和字号比例。箭头须规定各流类的箭身、箭头形状、线宽、线型与实际接入对象。有明确偏差的项必须实际修改：【运行时填入 ', '.join(DIMENSIONS)】

### 选题

你负责从正文定义首张图的主题，优先遵循收到的首图职责和本次图件要求。对比至少两个真正不同的主线，选择最有解释力且正文支持的一条，给出英文主题、对应正文段号、建议布局及图注。旧图和旧图注仅反映已有安排，布局与主题均可重定。不可把四种方法自动画成虚构的一条工程流水线。将结果写为 theme.json，包含 title、claim、paragraphs（正文段号整数数组）、alternatives、layout、caption。只写当前目录。
【运行时填入 material】

### 首稿

从空白画布实现下述选题。英文科研主图，单页约 150 mm 宽，交付本目录的 draw.py，独立运行时输出 figure.pptx。只用 python-pptx 原生可编辑对象画工程示意。先完成布局，再处理样式和内容。图内只保留必要英文标签。正文与样图如下。只写当前目录。
【本轮主题】
【运行时填入 json.dumps(theme, ensure_ascii=False)】
【运行时填入 material】

### 布局、样式、内容审查

第一幅是当前渲染成品，其余是库内样图。按布局、样式、内容的顺序执行本轮 Skill 验收。按约150 mm实际尺寸。判定主题是否服务正文列出的关键主张，并须验证是否满足本次图件要求和首图职责；若职责为通用架构，查明是否误将工程案例当主框架。写 review.json，形如 {"theme":"pass或revise","theme_evidence":"明确段号和依据","checks":[{"stage":"layout","status":"pass、revise 或 unverified","evidence":"成品部位与表现","reference":"实际样图特征","test":"改动对象及如何确认完成"},{"stage":"style", ...},{"stage":"content", ...}]}。根据问题给出整图重排或局部修改方案及前后验证。只写当前审阅目录。
【主题】
【运行时填入 json.dumps(theme, ensure_ascii=False)】
【独立视觉验收】
【运行时填入 json.dumps(visual, ensure_ascii=False)】
【运行时填入 material】

### 实际重画

【运行时填入 '' if plan else priorities.get(overall, '')】在同一审改会话中只改一轮。【运行时填入 task】【运行时填入 f'保留已核实的技术内容。必要时修正已经查明的主题偏移和图注，并写 {next_version}/theme-update.json，含 title、claim、paragraphs、caption。只写指定版本。\n'】【运行时填入 json.dumps(result, ensure_ascii=False)】
【运行时填入 material】
