# 构件级病害定位主图：图注与复验记录

## Suggested caption

**Framework for component-level defect localization.** The image branch produces a defect mask in the original inspection view, while the contextual branch identifies candidate bridge components from a model registered to that view. The framework checks the spatial overlap between the mask and the candidate regions. Verified associations link the component ID, defect location, and source image; ambiguous associations are routed to manual review. The inspection scene, mask, component model, and example record are schematic and do not represent measured detection results.

## 参照与取舍

1. **主样图：`references/figures/SAM-Fig1.png`**，Kirillov 等，[Segment Anything，ICCV 2023，Fig. 1](https://openaccess.thecvf.com/content/ICCV2023/papers/Kirillov_Segment_Anything_ICCV_2023_paper.pdf#page=1)。对照了实图和[图注、正文 Introduction 的 Task / Model 段](https://arxiv.org/html/2304.02643#S0.F1)。采用 (a) 同场景图像与掩膜的对照、(b) 两个独立入口及平面文字矩形、(c) 浅蓝结果对象与处理区域分开。没有引入原图的提示类型、标注训练回路或照片。
2. **辅助样图：`references/figures/Bridge-VQA-Fig1.png`**，[Visual question answering for bridge damage inspection using a multi-modal large language model，Automation in Construction，Fig. 1](https://www.sciencedirect.com/science/article/pii/S0926580526003663)。对照了实图及任务所附说明：左下原始工程图窗与右下输出图窗保留同一局部；后者与语义输出相邻。期刊网页未能读取，原文图注和正文标为**未核验**。未复用照片、热图和原图内部模型结构。
3. **补充查证：**参照库 `参考图/02-Latent-Diffusion-CVPR2022-Fig3.png`，Rombach 等，[High-Resolution Image Synthesis with Latent Diffusion Models，CVPR 2022，Fig. 3](https://openaccess.thecvf.com/content/CVPR2022/papers/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.pdf#page=4)，核对了实图、[Fig. 3 图注与第 3 节方法](https://arxiv.org/html/2112.10752#S3)。仅用于复核跨区输入是否能沿箭头追至真正的接收模块；不用其配色、回路或内部结构。已读资料库样式索引及《论文画法与配色》README；任务内两图的优先级不变。

## 同宽复验

**判定：可交付（180 mm 宽，双栏主图假设；期刊未指定其他尺寸）。** 对三张全图（本图和两张指定样图）做了 1063 px 等宽对照，再检查局部。成品为 180 × 60.1 mm，白底，无图内解释句；正文结论以原稿为准。

| 样图局部及可见做法 | 本图实际表现 | 判定及依据 |
|---|---|---|
| SAM Fig. 1(a–c)：主任务、处理和数据对象在白底上有可辨区域；Bridge-VQA 左下与右下保留成对大图窗 | 先见左侧成组证据，后见更大的共视角叠加图、右侧记录与审查。三区标题同基线；左右主体至画布边均约 2.6 mm。右下留白对应流程终止，不填占位内容 | 通过；核心面积让给证据窗和重叠校核，分区不靠堆框或大空带 |
| SAM Fig. 1(a)：输入图和输出掩膜保留视角；Bridge-VQA 输入和结果用同一工程对象承接输出语义 | 左侧四窗等尺寸（约 24.1 × 16.1 mm），两列各自共用左右沿和中轴。模型、掩膜、候选、叠加和记录沿用同一投影及裁切比例，病害多边形在各图窗使用同一组局部顶点；中央放大显示蓝色斑块落在 C1 而未落在 C2 | 通过；盖梁、墩柱和病害的相对位置不变。巡检场景多画的桥面和明暗仅交代现场语境 |
| SAM Fig. 1(b)：浅黄模型区、浅绿图像支路、浅紫提示支路、浅橙双路汇合；(c) 浅蓝承载数据 | 从指定 PNG 取样：证据区 `#FFF2CC`，图像操作 `#D5E8D4`，构件操作 `#E0D5E7`，重叠校核 `#FBD497`，核验记录 `#DAE3F3`。审查是灰色终点，不借用结果蓝；窗内蓝色为掩膜，紫色区域为构件候选/被关联构件 | 通过；按角色转用颜色，不复制照片着色，不以色彩暗示性能。浅橙在本图内额外容纳共视角示意，因校核是论点 |
| SAM Fig. 1(b) 的常规衬线模块字、(a–c) 面板说明的粗字角色；Bridge-VQA 图窗旁有直接的名称与结果 | Liberation Serif，近黑 `#222222`；分区标题粗体约 10.9 pt，常规标签和步骤文字约 8.4–10 pt，构件号约 8.2 pt。标题/标签独立可编辑，操作字居中。记录三行字段的键和值分别同边对齐 | 通过；采用可见样图的衬线及粗细层级，不照抄样图长说明；逐项检查 C1/C2、I1 和方位相同 |
| SAM Fig. 1(b) 编码支路以细、实线小箭头走向两个端口，Fig. 1(c) 按实际方向走线 | 8 条深灰 `#585858`、约 0.71 pt 的实线连接，使用小型尖箭头而非块箭头；上下支路分别沿各自中线依次穿过输入、操作、证据，分别进入校核左边两个高度。右侧两个出口直达同宽、共用左沿/右沿/中轴的记录及审查框，标签置于各自箭头上方 | 通过；左侧最短通道约 3.4 mm，两入口约 23.8 mm 分开，输出通道约 15.1 mm。无交叉、绕线、串联误读或假设反馈。Verified 端口对正记录图窗所在高度；Ambiguous 端口对正审查框中心 |
| SAM (a) 视窗标签与相应图窗成组，(b) 两路矩形明确归属 | 左侧大框覆盖两条支路的共同外缘，各输入、操作框、证据窗与其同列对象等宽共轴。上下各排输入和证据窗共用上/下沿，操作块按阅读轴居中而不是强行等高。校核窗、操作名与 Shared view 在校核框内共中轴；右侧记录图窗与标题共中轴，字段分列 | 通过；对应的两组图窗与步骤文字可逐行追读。左侧上下两图窗间隔约 7.7 mm，供上排标签及分组留白。中央校核框对应左侧两证据窗的组合上/下沿；右区审查框略低，留给记录字段独立空间 |
| 正文 1–3 段：两路证据在共同参考下校核；不明确时人工审查 | Inspection image I1 → Segment defect → Defect mask；Registered model → Identify candidates → Candidate regions；两者 → Check spatial overlap；Verified → Verified record，Ambiguous → Manual review。记录给出 C1、盖梁表面及 I1，图窗同时保留病害在盖梁上的局部轮廓 | 通过；不增加阈值、评估数值、数据集或未提供的回写机制；不使用第三方图像或标识 |

## 文件核验

首轮实际渲染发现主题阴影使窗体产生非预期叠加，且最小记录窗内 C1 换行；已禁用形状的主题阴影并增加构件标签的单行宽度。同宽复验确认不再出现该问题，8 个箭头的端点仍清楚。`framework.pptx` 是一页原生图形，结构检查得到 19 个原生组合、87 个原生形状/文字框（其中 43 个自由形状）、8 条带箭头的原生连接线、0 张嵌入图片；图窗、模块和记录各按语义分组。用 LibreOffice 实际渲染，PDF 字体已嵌入、无栅格图像对象，PNG 为 300 dpi。未在 Microsoft PowerPoint 桌面版中实测，也未在其他未指定栏宽下验收。
