# Framework 主图复验记录

**判定：可交付。** 按假定的 180 mm 双栏图宽排版。图面约 180 × 67.3 mm，正文标签约 7.6–9.0 pt，分区标题约 10.9 pt。已将两张指定样图和成图缩至同一显示宽度，检查整图和局部，并用 LibreOffice Impress 打开、导出 PPTX 检查渲染。期刊指定栏宽和 Microsoft PowerPoint 实机渲染未核验。

| 核验项 | 样图局部与可见做法 | 本图对应位置与判定 |
| --- | --- | --- |
| 整图占位 | SAM 图 1(a–c) 使用并列分区和统一的衬线字层级；Bridge-VQA 图 1 并列视觉和语义处理区，给融合和输出留出空间 | 通过。左侧两路同权重，中央叠合图窗展现主要技术关系，右侧上、下分别落到记录与复核。中右间距承担分支和状态标签。 |
| 工程视角 | SAM 图 1(a) 输入和掩膜复用同一场景；Bridge-VQA 图 1(a,d) 对应工程图窗和定位结果 | 通过。各图窗采用等宽、等高、同裁切，盖梁下缘、桥墩正面边界和裂缝像素位置保持对应；绿色掩膜与紫色 P2 区域叠合可直接辨认。注册模型以灰色线面示意，候选图才着色。 |
| 配色与边界 | SAM 图 1(b) 浅黄包围绿、紫两支路与橙色汇合模块；图 1(c) 浅蓝数据对象 | 通过。绿色用于图像分割与掩膜，紫色用于构件证据，浅黄色分区容纳橙色空间校核，浅蓝用于已核实记录。浅灰复核框与虚线共同辨识歧义去向；所有标签统一近黑色。 |
| 字体与箭头 | SAM 图 1(a–c) 衬线字、醒目的分区标识、灰色细线箭头和收尖箭头；图 1(c) 可见虚线支路 | 通过。分区标题加粗、短标签常规字重。证据线分别入叠合窗口两个端口，叠合窗口直连校核框，校核框的两个出口分别通向记录和人工复核。实线和虚线均有方向和状态对应，无交叉。 |
| 模块轴线与间距 | SAM 图 1(b) 端口对正和父子框分层；Bridge-VQA 图 1(b,c) 同系列模块与图窗沿各自读序对齐 | 通过。左侧两排共同左右沿，图窗、流程块、图窗逐列同轴，排内箭头水平；两层间距约 3.7 mm。中央外框齐两排外缘，叠合图窗、下行箭头与校核框共轴。右侧两个输出框左右齐边；记录偏上、复核偏下以腾出各自走线和状态标签。 |
| 内部图文与可编辑性 | SAM 图 1(a) 标签居中配图窗；Bridge-VQA 图 1(d) 输出图文各有清晰阅读位置 | 通过。图窗名称与帧标识沿图窗中心布置，记录字段共用左沿。修正初稿中重复的候选图窗和未直接接入图窗的两路证据线，复验了 PowerPoint 源文件的组合、文本、轮廓和连接线。PPTX 无嵌入图像。 |

主样图为 Kirillov 等 ICCV 2023《Segment Anything》图 1，使用本地指定图核对三分区、字体、箭头、颜色及同场景配对，交叉查阅了图注和论文页面。 [论文](https://openaccess.thecvf.com/content/ICCV2023/papers/Kirillov_Segment_Anything_ICCV_2023_paper.pdf#page=1)

辅助样图为《Visual question answering for bridge damage inspection using a multi-modal large language model》图 1，使用本地指定图核对输入与定位输出的视图对应和跨分区端口，交叉查阅了出版页正文索引。成图中的场景、裂缝、掩膜、构件、记录 ID 均为原创示意。 [出版页](https://www.sciencedirect.com/science/article/pii/S0926580526003663)

## 建议英文图注

**Component-level defect localization.** A suspected defect is segmented in the inspection image while retaining its image location. A registered component model identifies candidate regions in the same view. The mask and candidate regions are overlaid for a spatial overlap check. Verified associations yield a record linking the component ID, defect location, and source image. Ambiguous associations are routed to manual review. All views and identifiers are schematic.
