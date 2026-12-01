# 构件级病害定位主图复验

**可交付，图宽 180.3 mm。** 已检查同宽样图、单页 PDF 和 PowerPoint 对象结构。构件、裂缝和掩膜为自绘示意。

- 主样图为 Kirillov 等《Segment Anything》图 1，查阅了正式论文图注及 Task、Model 正文。(a) 的输入与掩膜使用相同视角，(b) 的淡绿和淡紫分支沿独立端口接入同一校核区域，(c) 的淡蓝用于数据对象。 [ICCV 2023 正式论文](https://openaccess.thecvf.com/content/ICCV2023/papers/Kirillov_Segment_Anything_ICCV_2023_paper.pdf#page=1)
- 辅助样图为《Visual question answering for bridge damage inspection》图 1。已核对任务附带原图与说明，参考其中工程图窗和结果窗的对应、分区间的细箭头。当前环境无法访问出版页面，正式图注和正文未核验。 [出版页面](https://www.sciencedirect.com/science/article/pii/S0926580526003663)
- 补充核对 Rombach 等《High-Resolution Image Synthesis With Latent Diffusion Models》图 3、图注与 §3.3，以不同处理区通过独立端口汇合的布局辅助检查。 [CVPR 2022 正式论文](https://openaccess.thecvf.com/content/CVPR2022/papers/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.pdf#page=4)

| 核验项 | 样图局部及可见做法 | 本图对应位置、实际表现与判定 |
|---|---|---|
| 整图与层级 | SAM 图 1(b) 用浅色外框组织模型单元，图 1(a) 在模型以外保留输入和结果。VQA 两侧保留工程图窗。 | 通过。左侧输入、中央双路关联、右侧结果组织清楚。左右外边距各约 3.0 mm。校核两侧空隙用于分支走线和状态标签。 |
| 模块边界与居中 | SAM 图 1(b) 两路编码器入口独立，汇合模块端口与相应支路对齐。 | 通过。输入窗、操作框、证据窗各自成纵列，列内左右边和中轴一致。每条横排的三个模块端口同轴。主框覆盖两路操作及证据，并包含共享校核。右侧记录和人工复核共用左右边及中轴。 |
| 图文和视角 | SAM 图 1(a) 输入与掩膜配对。VQA 工程图窗与右下结果窗保留对象对应位置。 | 通过。六个视窗共用桥面、梁、墩和角标的相对位置。图像裂缝、蓝色掩膜与紫色候选梁可在同一局部坐标下比较。标题在各自画面上方居中，记录的三个字段共用左缘。 |
| 文字与色彩 | SAM 图 1(b) 用近黑衬线字、淡黄分区、淡绿和淡紫支路、暖橙汇合模块，图 1(c) 用浅蓝表示数据。 | 通过。本图按相应角色安排浅色。蓝色掩膜、紫色构件跨视图保持语义，所有文字近黑。主要标签为 8.3–10.1 pt，短状态与图像 ID 为 7.2 pt。早期折行和阴影已在终稿中消除。 |
| 全部连线 | SAM 图 1(b) 用细实线和小箭头，VQA 图 1 用直线或正交折线跨区，LDM 图 3 用独立端口。 | 通过。逐条核对 8 个箭头。上下支路都按输入→操作→证据→空间校核连接。校核上部直连已核验记录，下部独立转向人工复核。各线无交叉，状态标签避开外框。 |
| 原文与编辑性 | SAM 图 1 的不同技术单元各自成组。 | 通过。记录包含构件 ID、图像内的掩膜位置及源图像 ID，含糊匹配进入人工复核。单页 PPTX 内含 10 个原生组、67 个形状或文本框、62 个连接线对象，包含 8 个流程箭头及 0 个图片对象。 |

## 建议英文图注

**Framework for component-level defect localization.** A defect mask retains its position in the source image, while registered component regions identify candidates in the same view. Spatial overlap is checked before a verified record links the component ID, defect location, and source image. Ambiguous associations are sent for manual review. The inspection view, mask, and component regions are schematic.
