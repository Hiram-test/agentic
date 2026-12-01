# 论文主图知识库 · Framework

仅收方法框架、系统总览以及承担主要论述任务的框架式主图。实验装置和独立结果对照属于另外的用途，后续分别采样。本分库按对象反查，比较的是已观察的主图样本。表中画法是带来源的用法记录，未估计论文总体使用频率。

[对象画法索引 CSV](对象画法索引.csv) · [原图采色 CSV](论文原图采色.csv) · [结构化 JSON](框架图知识库.json)

## 何时需要自绘

1. **只要读者认出名字，就用文字。** 裂缝定位、校核、编码器或特定风速变量可以用词、数学符号、分组位置和实际端口。优先检查删去图标后是否损失信息。
2. **只有形状、位置或结构承担关系时才自绘。** 典型任务是读出构件如何装配、哪个点对应哪个位置、模态如何汇合、特征是否改变维度。画到刚够说明该关系的层级。
3. **实际结果、外观和现场对应采用证据材料。** 输入图、实际掩膜、BIM 输出、点云或现场照片按同对象配对。开发中的机制示意可用自绘配对并清楚注明。
4. **展示风时先定含义。** 只要交代输入名称，写 Wind speed、Wind direction 或 Weather data。天气图标用于识别一组气象信息。风机剪影指风电设施或发电数据。表达方向的线箭头要有参照轴或受作用对象。当前 Framework 样本看到了类别图标，却没有足够样本判断“风图标”出现频率。
5. **保持来源的画法成套。** 颜色、形状、箭头和文字层级随纸面用途取样。SAM 与 LDM 各自的浅色有不同角色，同名对象可用不同颜色。

## 对象反查

| 对象 | 主图中观察到的形状 | 原图位置 | 它表达什么 | 转用条件 |
|---|---|---|---|---|
| 桥梁 | 真实照片 | [BIM 顶端 Bridge Asset](https://www.sciencedirect.com/science/article/pii/S0926580525001682) | 指明实际管理资产；两侧工作流从同一对象开始 | 对象仅需定名时可写 Bridge asset；需要关联特定工程时才引入真实照片。 |
| 桥梁 | 三维实体与点云 | [SYN 上半部 3D Bridge Model Generation 与 Point Cloud Sampling](https://www.sciencedirect.com/science/article/pii/S0926580525007812) | 三维几何进入采样，点云是该几何生成的数据 | 扫描、遮挡、几何或构件关系是流程的一环时，才保留三维视角。 |
| 构件 | 照片内空间位置或数字模型图窗 | [BIM 左侧 Bridge Drawings、3D Modeling、IFC 及右侧 Inspection Task](https://www.sciencedirect.com/science/article/pii/S0926580525001682) | 图纸、模型、巡检资料分别是工作流的输入或产物 | 若仅罗列对象类别，用短标签；构件间空间关系要被读到时才画形状。 |
| 构件 | 按部件着色的三维形状 | [SYN 上半部 Validation for Semantic Segmentation](https://www.sciencedirect.com/science/article/pii/S0926580525007812) | 颜色服务于部件类别或分割结果，整体系保留装配关系 | 仅在构件分类或几何对应是图意时采用，色类随稿件定义。 |
| 裂缝与病害 | 文字矩形 | [SLAM Crack Detection and Segmentation、Crack Quantification、Crack Localization](https://www.sciencedirect.com/science/article/pii/S0926580523003072) | 告诉读者工作流有哪些阶段 | 若主图只交代步骤，不为裂缝、定量、定位各配一个图标。 |
| 裂缝与病害 | 原图与模型输出配对 | [VQA 左下 Image 与右侧图像、热区及回答](https://www.sciencedirect.com/science/article/pii/S0926580526003663) | 保留模型回答需要对应的现场位置 | 主图承诺定位、形貌或实际结果时，用对应原始图与有来源的输出。合成示意须明确。 |
| 编码器 | 有文字的平面矩形 | [SAM 图 1(b) image encoder、prompt encoder](https://openaccess.thecvf.com/content/ICCV2023/papers/Kirillov_Segment_Anything_ICCV_2023_paper.pdf#page=1) | 区分图像与提示两类输入和两条编码支路 | 编码器内部不是读图任务时，用矩形、标签和真实端口即可。 |
| 编码器 | 梯形／楔形 | [LDM 左侧像素域与潜空间之间的编码器 ℰ](https://openaccess.thecvf.com/content/CVPR2022/papers/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.pdf#page=4) | 编码器与潜变量直接相接；形状辅助读者辨认变换角色 | 需要强调跨表示边界时可用；涉及实际压缩比例时另用维度标注。 |
| 编码器 | 立体张量＋文字模块 | [AE 下半部 Wide-Area Feature Extraction Branch](https://www.sciencedirect.com/science/article/pii/S0306261926004757) | 编码、量化、代码本和离散表示属于不同对象 | 立体图主要用于多维表示或分块；编码器本身仍可用文字块或楔形。 |
| 解码器 | 横向文字矩形 | [SAM 图 1(b) 顶部 lightweight mask decoder](https://openaccess.thecvf.com/content/ICCV2023/papers/Kirillov_Segment_Anything_ICCV_2023_paper.pdf#page=1) | 接收两种编码并输出有效掩膜 | 要读懂的是汇合对象与结果，形状可以简单。 |
| 解码器 | 与编码器呼应的楔形 | [LDM 左下像素空间 ℰ 下方的 𝒟](https://openaccess.thecvf.com/content/CVPR2022/papers/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.pdf#page=4) | 从潜变量返回像素空间 | 仅在图上确有编码—表示—解码关系时采用成对画法。 |
| 神经网络 | 文字模块 | [AE 上部 minLSTM Encoder / Decoder 与 DRN](https://www.sciencedirect.com/science/article/pii/S0306261926004757) | 命名算法角色、交代串接次序 | 整图只介绍方法组成时，用文字模块；内部网络细节交给需要读它的图。 |
| 神经网络 | 可见子结构与端口 | [LDM 中央 U-Net 及内部 Q/K/V 单元](https://openaccess.thecvf.com/content/CVPR2022/papers/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.pdf#page=4) | 表达条件实际进入哪些操作、以及跳接关系 | 输入位置、共享、反馈或拓扑决定读图时，用少量内部结构说明具体机制。 |
| 神经网络 | 标签、特征块与层序列 | [VQA Vision encoder 与多模态编码／解码分区](https://www.sciencedirect.com/science/article/pii/S0926580526003663) | 文字标明算子，特征序列承担读图关系 | 只有 token 流或多模态拼接是主张时才展开。 |
| 风 | 天气符号＋文字；风机剪影＋文字 | [AE 左上 Wind Farm Data Inputs](https://www.sciencedirect.com/science/article/pii/S0306261926004757) | 天气符号标识天气数据，风机标识风电，不分别编码风速或风向 | 天气是多个输入组之一时可考虑一个组级图标；风速、风向仍以变量名或数值交代。 |
| 风 | 气象组符号、风机剪影和操作流程 | [RSER Observed Meteorology、NWP、System Observations](https://www.sciencedirect.com/science/article/pii/S1364032126002406) | 符号帮助辨认数据来源和阶段；风场没有用一个装饰图标代替 | 综述总览面向广泛读者时可用，科研方法框架里只有名称时优先短标签。 |
| 监测数据 | 曲线、点云、热区或文字标签 | [SYN 扫描模拟与点云完成模块](https://www.sciencedirect.com/science/article/pii/S0926580525007812) | 区分完整点云、部分扫描和补全结果 | 真实数据关系要被比较时用相应结果；只列采集项时用变量名。 |
| 输入与输出 | 同场景图像＋结果／掩膜 | [SAM 图 1(a) 输入图像与有效掩膜](https://openaccess.thecvf.com/content/ICCV2023/papers/Kirillov_Segment_Anything_ICCV_2023_paper.pdf#page=1) | 同一任务的输入、提示和输出各自可见 | 示意可自绘配对；宣称实际能力时用实际模型输出。 |

## 原图与采色

色值是在已存原图的指定像素区域采样，可在 CSV 中重算。JPEG、源 PDF 渲染和抗锯齿可能使读数与原绘图色值略有差别。热图、照片和模型状态本身的颜色应按原图语义保留。

### SAM · Segment Anything

ICCV 2023 · 图 1｜(a) 任务、(b) 模型、(c) 数据。模型分区底 #FFF2CC；掩膜解码器底 #FBD497；提示编码器底 #E0D5E7；图像编码器底 #D5E8D4；模型分区描边 #FFE699；掩膜解码器描边 #F5A748；提示编码器描边 #C091D4；图像编码器描边 #8EBA76。 [正式论文](https://openaccess.thecvf.com/content/ICCV2023/papers/Kirillov_Segment_Anything_ICCV_2023_paper.pdf#page=1)

### LDM · High-Resolution Image Synthesis with Latent Diffusion Models

CVPR 2022 · 图 3｜像素空间、潜空间与条件输入。像素域底 #F8CECC；潜空间底 #D5E8D4；编解码器填充 #DAE8FC；Q/K/V 单元底 #FFE6CC；潜变量条填充 #547856；像素域描边 #B7534F；潜空间描边 #81B265；编解码器描边 #6C8DBE。 [正式论文](https://openaccess.thecvf.com/content/CVPR2022/papers/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.pdf#page=4)

### SLAM · Crack assessment using multi-sensor fusion SLAM and image super-resolution for bridge inspection

Automation in Construction · 图 1｜采集、检测与分割、定量、定位。框架浅灰底 #F3F3F3；步骤框内底 #FFFFFF。 [正式论文](https://www.sciencedirect.com/science/article/pii/S0926580523003072)

### BIM · Automating inspection data from bridge management system into bridge information model

Automation in Construction · 图 3｜几何工作流、数据融合、运维工作流。几何工作流蓝线 #134D7B；融合工作流绿线 #2C721A；运维工作流橙线 #BE4802。 [正式论文](https://www.sciencedirect.com/science/article/pii/S0926580525001682)

### SYN · Unified data synthesis for automated 3D Visual Inspection and digital twinning of bridges

Automation in Construction · 图 1｜地面真值生成、模拟不完整扫描。第二模块蓝紫轮廓 #4463C0；验证面板蓝紫字或线 #657688；桥体模型源图中灰 #797873；桥体模型源图深灰 #535353；桥体模型源图较浅中灰 #7F7E7A。 [正式论文](https://www.sciencedirect.com/science/article/pii/S0926580525007812)

### VQA · Visual question answering for bridge damage inspection using a multi-modal large language model

Automation in Construction · 图 1｜输入、视觉编码、融合编码、多模态解码。视觉编码区域蓝色块 #D1E0F3；融合编码区域橙色块 #F6DCCD；多模态解码区域绿块 #D8E5C7。 [正式论文](https://www.sciencedirect.com/science/article/pii/S0926580526003663)

### AE · A joint deterministic and probabilistic wind power forecasting method integrating wide-area meteorological representation learning

Applied Energy · 图 1｜输入、气象特征提取、预测与联合优化。局部输入与特征分支底 #FFF9E6；蓝色处理模块填充 #4883BB；右侧预测与优化分区底 #F9EDED。 [正式论文](https://www.sciencedirect.com/science/article/pii/S0306261926004757)

### RSER · Datasets for wind energy forecasting applications: A comprehensive review and benchmarking perspective

Renewable and Sustainable Energy Reviews · 图 1｜天气预报与发电预测的数据流程。天气预报区标题底 #DD81C4；流程卡片浅青底 #B5F1F1；流程节点深蓝标签底 #0B2A6A。 [正式论文](https://www.sciencedirect.com/science/article/pii/S1364032126002406)

参考原图供学习与对照。可编辑提取件按可复用画法重新绘制。涉及第三方图像、数据或实际项目时，保留出处并按适用授权使用。
