# 英文图注

**Component-level defect localization framework.** The image branch segments a suspected defect and retains its location in the source image I₁. The contextual branch identifies candidate component regions from a registered model in the same view. The spatial overlap check associates the mask with component P2 in the illustrated case. A verified record links the component ID, the mask location and the source image. Ambiguous associations are routed to manual review. All views, regions and masks are schematic illustrations.

# 样图对照与复验

主样图为 Kirillov 等《Segment Anything》图 1（ICCV 2023）。查阅本地实图、参照库样式说明及论文的图注和方法。辅助样图为《Visual question answering for bridge damage inspection using a multi-modal large language model》图 1（Automation in Construction）。已查看本地实图、样式说明和出版商索引摘要。出版商正文页面返回 403，辅助样图的原论文图注与正文未核验，视觉对照以指定实图为依据。[SAM 论文](https://openaccess.thecvf.com/content/ICCV2023/papers/Kirillov_Segment_Anything_ICCV_2023_paper.pdf#page=1) · [Bridge-VQA 出版页](https://www.sciencedirect.com/science/article/abs/pii/S0926580526003663)

| 样图局部及做法 | 本图位置、实际表现及判定 |
| --- | --- |
| SAM 1(a) 配对输入图像与蓝色掩膜，图窗有细描边和窗下标签。Bridge-VQA 1(b,d) 保留输入与输出的现场视角。 | 五个图窗采用同一裁切和尺度。巡检图的裂缝、白底掩膜及叠加图中的蓝色掩膜使用同一轮廓与局部坐标。P1、P2 在候选图和叠加图上保持位置，叠加后仅 P2 加深。通过。 |
| SAM 1(b) 绿、紫矩形区分处理支路，浅黄承载方法组，橙色承载汇合操作。SAM 1(c) 浅蓝区分数据对象。 | 图像处理用绿底，构件识别用紫底，重叠校核用浅黄组和橙色操作框，已核实记录用浅蓝。人工复核用中性灰表示另一处置状态。蓝色掩膜为类别标记，图中没有数值色标。通过。 |
| SAM 1(a,b) 使用衬线标签和深灰细箭头，1(b) 的两路分别进入汇合模块。 | Times New Roman 近黑色，栏目与输出名用粗体，步骤用常规字重。两行各自共用水平轴，八条原生细箭头沿各自轴水平前进。两路进入校核框左侧的独立位置，右侧分别通向已核实记录与人工复核。逐条核对端口、方向及标签净空，无交叉。通过。 |
| SAM 1(b) 通过共用版面边界组织模块，1(a) 同级局部示例对齐。 | 输入图窗与证据图窗各自共用左右沿及中轴，同排图窗共用上下沿。两处理框等宽并对正相邻图窗中心。校核框覆盖并贴齐两排图窗的组合外沿，内部操作、叠加窗和标签共用中轴。两个结果框同宽同轴，框中心附近接收各自箭头，记录框增高容纳字段。外侧版心边距约 3.2 mm，箭头通道约 5.3–7.0 mm（按 180 mm 图宽折算）。通过。 |
| SAM 图 1 的方法与结果分区、样图完整图幅的图文层级。 | 以 180 mm 双栏图宽假设作等宽渲染对照。重心由中部的双路证据与叠加图承担；掩膜窗留白保留位置坐标，行间留白分开两路证据。等宽复验确认记录字段无折行，掩膜与构件标签互不遮挡。通过。 |

**结论：可交付。** 复验基于 PPTX 导出的 PDF 渲染及 PPTX 内部对象结构。图中场景、构件和掩膜均为自绘，说明性图注置于本文档。目标期刊的最终栏宽尚未指定，采用 180 mm 双栏宽度验收。
