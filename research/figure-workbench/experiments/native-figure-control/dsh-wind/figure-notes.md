# Framework 主图：图注与复验

**判定：可交付（按 180 mm 双栏图幅样张）**。单页 180 × 61.1 mm。`framework.pptx` 是编辑源；`framework.pdf` 为矢量稿，`framework.png` 为 300 dpi 预览。未提供目标刊物版心，未判定单栏缩印。

## 建议英文图注

**Fig. X. Framework for wind-induced bridge-response identification.** Wind speed and direction and deck acceleration are aligned in shared time windows. Windows with missing or misaligned observations are excluded. Wind-condition groups and spectral and cross-sensor features from the retained windows are combined to identify candidate dominant frequencies and spatial response patterns. Comparison across wind-condition groups yields an interpretable pattern with a plausible association with wind, or a review flag when the evidence is insufficient. The association does not establish causation. Window IDs, group membership, sensor positions, the spectrum, and the spatial profile are schematic; no field measurements or thresholds are shown.

## 样图依据

1. **主样图：Applied Energy Fig. 1，`references/figures/Applied-Energy-Fig1.png`**，[*A joint deterministic and probabilistic wind power forecasting method integrating wide-area meteorological representation learning*](https://www.sciencedirect.com/science/article/pii/S0306261926004757)。读取了任务附的实图、说明及库内对象画法与采色条目；出版社页面未能取回，未独立核验该文图注及正文。上部的两个有向输入行和下部的中间表示块均和各自的接入位置相邻；近黑细线配实心三角用于主数据流。直接采样左区 `#FFF9E6`、中部 `#F7F5FA`、右区 `#F9EDED`，分别用于观测与表示、证据核对、输出。浅蓝 `#DBEEF4` 与浅玫瑰 `#F1DCD9` 来自输入小格，用于本图的风窗口和异常窗；保留样图用颜色区分数据角色的做法，不沿用其过去/未来语义。蓝 `#4783B9`、紫 `#7F639E` 只用于区分本图的谱示意和传感点关系。采用样图的衬线字体层次（相近的 Times New Roman，粗体分区及模块名、常规标签、斜体变量），不搬用深底白标签、风机、反馈线或训练约束；当前稿件不包含相应对象或流程。
2. **辅助样图：GraphCast Fig. 1，`references/figures/GraphCast-Fig1.png`**，[Science 论文](https://doi.org/10.1126/science.adi2336)，已读[作者稿 Fig. 1 图注及 GraphCast 节](https://arxiv.org/html/2212.12794)。借鉴 (d)–(f) 中输入位置和表示转换画在实际对应点上的做法：本图在输入桥面、跨点表示和输出空间轮廓中保留点位次序，轮廓上的点以垂线落回相应桥面位置。未借用网格、地球素材或滚动预测关系。
3. **库内补查：LDM Fig. 3**，`参考图/02-Latent-Diffusion-CVPR2022-Fig3.png`，[CVPR 论文](https://openaccess.thecvf.com/content/CVPR2022/html/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.html)，已读[作者稿 Fig. 3 图注及 §3](https://arxiv.org/html/2112.10752)。右侧条件用独立分区和明确端口接入主体，作为多路关系与分区层级的对照；未使用其配色或模型流程。

## 同宽成图复验

将主样图、成图和 GraphCast 实图同宽放置，对照 180 mm 矢量稿的光栅样张。复验先看整体、再追各连接。成图比 AE Fig. 1 减少了技术模块和数据面板，符合概念框架范围；左半区承担输入、筛查及双路表示，右半区为两路汇合、核对及其输出。未发现需要填充的无功能空带；核对列上、下留白使折线和分叉不进入内容区。初版出现主题阴影、部分长标题越框、箭头过宽；终版移除主题效果、缩短标签并缩小箭头，同宽复验确认无越框、贴线和多余效果。

| 样图局部和做法 | 本图对应位置、实际表现和判定 |
|---|---|
| AE 左侧输入单元的左右沿、直达相邻模块的端口 | 风和桥面卡同宽、同左右沿及中轴；表示列双卡同样齐边。两列的上卡上/下沿分别对齐，下卡上/下沿分别对齐；四条输入与筛查出线在两条行中轴上水平走线。筛查框覆盖两排共同外缘，顶端与风卡、底端与桥面卡齐。起始输入至筛查净距 5.1 mm，筛查至表示净距 5.8 mm。通过。 |
| AE 左上时序格重复表示状态、下部用实体小格呈现中间表示 | 筛查框成对时窗上下对齐，W₂ 的桥面一格以缺测符号标出，不进入保留组；其余 ID 在保留序列与两种风条件分组中复用。分组两行标签、格子左右沿与基线一致；风变量方格和标签按两列对齐。谱与跨传感点图示同排、说明同基线，标签与图示居中。通过。 |
| AE 中部多源融合端口；LDM Fig. 3 的条件路径沿净空进入主体 | 风组走上部直线，桥面特征走下部直线并在 x=620 的专用通道上折，从候选识别框左侧第二端口进入；两端口相隔 5.6 mm，无交叉。候选识别和跨组核对上下框同左右沿、同中轴，单条垂直下行线，框间 7.1 mm；A/B 两个状态格回指上游的风组。通过。 |
| AE 右部预测区同级出口；GraphCast (d)–(f) 保留变换两端的位置对应 | 两个输出上下同左右沿及中轴；上框与输入上沿齐，下框止于输入下沿，其高度不同以容纳空间轮廓。两输出均从各自左侧中轴进入；分叉置于核对框和输出框之间的 8.6 mm 通道，实点只标一处分叉。轮廓、桥面基线、三个投影点及上方标签共中轴；提示框内状态与标题居中。通过。 |
| AE 按信息角色分浅底区域、黑色细实线配三角箭头；GraphCast 无装饰性重复边框 | 三块分区顶底齐，间隔约 1.9 mm，外白边约 2.1 mm；主体卡与区域左右边距约 2.1 mm，底部留 3.2 mm。正文文字 `#222222`；大小 8.05–10.5 pt。数据流线 0.72 pt、实三角；虚线只用于示意位置投影或缺测状态，不作数据流。无照片、色条、热图或图内解释段落。通过。 |

**源文件核验：** 解包检查 15 个原生组合、102 个原生形状或文本框、20 段原生连接线（9 个流程箭头）、4 条原生自由曲线、0 张嵌入图片；PDF 不含栅格图像对象，字体已嵌入（渲染环境以 Liberation Serif 兼容替代 Times New Roman）。已检查成图的 9 条有向关系；无正文未支持的反馈、实测数值或因果结论。样图只作视觉对照，没有复用像素、数据或图标。
