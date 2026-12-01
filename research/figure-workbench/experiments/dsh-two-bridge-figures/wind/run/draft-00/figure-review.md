# 桥梁风致响应识别框架图复验

**成图判定：可交付。** 单页 150 × 51 mm，以实际尺寸 LibreOffice 导出、同宽样图及 PPTX 对象结构复验。PPTX 指定 Times New Roman，本机渲染使用度量兼容的 Liberation Serif，未在 Microsoft PowerPoint 中单独实测。

## 参照

- 主样图 **Applied-Energy-Fig1.png**，*Applied Energy* 图 1。左上观测区采用上下对齐的窗口条与分开的入口，中部标识中间状态，浅黄、浅紫、浅粉分别区分输入、融合与预测区域。主样图和随附样式说明已核验，论文检索摘要可见正文的三阶段框架说明，出版页访问受限，正式图注未核验。[论文出处](https://www.sciencedirect.com/science/article/pii/S0306261926004757)
- 辅样图 **GraphCast-Fig1.png**，*Science* 图 1(d)–(f)。已核验实图及作者公开版正文、图注。局部对象随表示变化可追溯，对应本图在观测、表示和比较中复用 A、B、C；比较中的无箭头连线表示同一窗口配对。[正式出处](https://doi.org/10.1126/science.adi2336) · [作者公开版](https://arxiv.org/html/2212.12794)
- 使用项目随附参照库副本。完整参照库及其独立采色说明未核验。

## 成图验收

| 核对项 | 成图证据 | 判定 |
|---|---|---|
| 整体与版心 | 横向五列，比较框最宽（33 mm），内部两层配对证据占据主体。左右各留 2.5 mm，上下各留 3 mm。 | 通过 |
| 模块边界 | 观测、表示和输出各列的上下模块等宽，左右沿和中轴重合。对应行沿同一对 12.5、38.5 mm 水平端口轴排列，同排共享上下沿。跨排筛查和比较贴齐两排的组合外缘。 | 通过 |
| 内部与留白 | 同标识窗口上下对齐，观测模块间留 7 mm 放置共用标签。表示和比较内部用轮廓明确风况分组，比较中的同标识竖向配对。筛查与输出内容居中，复核卡的留白对应较短的状态标签。 | 通过 |
| 箭头 | 主样图数据流图例的实线、实心三角箭头落实为八条 0.6 pt 水平连接，每段占 3 mm 白色通道。筛查和比较各有两入两出，逐条核对连接对象、方向和端口；两张输出卡均由比较模块直接引出。 | 通过 |
| 字形和配色 | 采用主样图的衬线粗体标题、常规对象名、斜体符号。字号 8–8.8 pt，统一近黑 #222222。三类角色浅底为 #FBF7E4、#F4F1F8、#F8EBEB，浅蓝格对应样图观测窗口。 | 通过 |
| 正文与编辑性 | 正文三段中的输入、筛查、表示、比较与两种输出均可追读。窗口格为符号示意。源件含 9 个原生组合、8 条附着式流程箭头及原生文本和图形，PPTX 无媒体资源。 | 通过 |

首轮渲染发现跨排端点偏移、默认阴影和长标签额外折行。改用组内原生连接端口，移除形状和线条的默认样式，按字宽设置换行并扩大共享标签空间。与首轮同宽复验后，八条连接均水平，阴影消失，长标签完整落在对应框内。

## Figure caption

Framework for identifying wind-associated bridge response patterns. Wind speed and direction and deck acceleration are aligned on shared observation windows, which are screened for missing or misaligned measurements. Matching window identifiers link wind-condition group membership to spectral and cross-sensor response features. Comparison across wind-condition groups supports identification of dominant response frequencies and spatial response patterns and flags windows with insufficient evidence for review. The framework assesses association. All graphical representations are schematic.
