# Framework 主图复验

**判定为可交付。** 以 180 mm 双栏图宽为工作假设，同宽查看成图和两张指定样图。PDF 为 180 × 59.6 mm，标签约 6.9–8.4 pt，分区标题 9.7 pt。目标期刊栏宽及样张未核验。PPTX 已用 LibreOffice 渲染，OOXML 含 5 个原生语义组、85 个原生形状及文本框、18 条原生连接线与原生自由路径，嵌入图片数为零。Microsoft PowerPoint 实机渲染未核验。

依次查看了以下原图、任务样式说明及参照库 Framework 对象画法与采色记录。

- 主样图为 Applied Energy 图 1，文件 `references/figures/Applied-Energy-Fig1.png`。核对了出版方公开方法段索引，出版页完整图注未能独立核验。[Cao 等，论文与方法段](https://www.sciencedirect.com/science/article/abs/pii/S0306261926004757)
- 辅助样图为 GraphCast 图 1，文件 `references/figures/GraphCast-Fig1.png`。核对了正式论文副本的图注及架构正文。[Lam 等，正式论文第 2 页](https://courses.seas.harvard.edu/climate/eli/Courses/EPS226/Sources/6-Graph-NN/2-Lam-etal-2023-DeepMind-weather-application.pdf#page=2)

| 核验项 | 样图局部及可见做法 | 本图实际表现及判定 |
| --- | --- | --- |
| 整体占位 | Applied Energy 的浅黄输入区、淡紫汇合区与右侧淡红输出区沿读序排列 | 五栏铺满横向版心，外侧留白约 1.8 mm，列间约 4.5 mm。底部留白容纳筛出分支。通过 |
| 横排边界及轴线 | Applied Energy 上方相连的处理模块沿数据流局部对正 | 五栏上沿、下沿及标题中心高度对正，各栏首个技术内框共用上沿。连续连接采用同高端口或短直角转接。通过 |
| 纵列及跨行 | Applied Energy 左栏的输入组共用左右沿 | 两个表示框和两个输出框分别同宽同轴。三个跨行内框的上下沿与表示组、输出组的组合外缘齐平。证据区两步骤及筛查区纵向步骤分别共用中轴。通过 |
| 框内对齐及净空 | Applied Energy 左上多源输入中的窗口色块成排，技术标签与图形留有间隔 | 共享窗口对应下方加速度轨迹界线，筛查的 Wind 和 Deck 两行共用窗口列。频谱和跨传感器图形并排，标签共基线。输出曲线和标签居中。移除原生默认阴影并修正 Wind 的意外断行后复查。通过 |
| 配色和字体 | Applied Energy 的输入、融合、预测分区采用浅色底，处理框为蓝色，粗体衬线标题配常规标签 | 采用原图像素色 #FFF9E6、#F7F5FA、#F9EDED 和 #4883BB。浅底及轮廓编码分区或表示角色，全部文字为 #222222，衬线粗体标题与常规标签可辨。通过 |
| 箭头和走线 | Applied Energy 使用细杆、实心三角头传送数据，汇合处有独立入口。GraphCast 图 1(d–f) 通过可定位的端点追踪表示变化 | 筛查后在单一节点分流，两路接入 Match windows 的独立端口。比较框分别向响应模式与复核标记输出。筛出窗口沿底部单独接入复核标记，其横线距分区下沿约 3.5 mm。全部路径可从起点追至终点，彼此无交叉。通过 |
| 工程信息和可编辑性 | Applied Energy 左上可追踪数据状态，GraphCast 图 1(d–f) 用空间位置帮助对照 | W₁、W₂、W₃ 贯穿时窗、配对和风况分组，频谱与跨传感器关系分别可见。输出示意表现沿桥面的空间响应。技术对象均由 PowerPoint 原生对象组成，无第三方图片进入成图。通过 |

## 英文图注

**Framework for wind-induced bridge-response identification.** Wind speed and direction are synchronized with deck acceleration over shared observation windows. Window pairs are screened for missing or time-misaligned measurements. For retained windows, wind observations are grouped by wind conditions, and spectral and cross-sensor features are extracted from deck acceleration. Matching by window links these representations to identify dominant frequencies and spatial response patterns. Cross-group comparison assesses plausible wind association. Screened-out or ambiguous windows receive a review flag. The association is observational and does not establish causality. The window assignments, traces, spectrum, sensor relationships and spatial profile are schematic.
