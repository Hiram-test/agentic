---
name: academic-figure-review
description: Use when reviewing or revising editable scientific diagrams against a selected paper figure. Turn visible style differences into concrete drawing requirements and verify the rendered revision.
---

# 科研作图审改工作流

适用于英文论文的通用架构图、方法流程图和输入—结果对照图。输入包括正文中支持图意的段落、待审图及可编辑源件、同类论文实图和图注。输出为可编辑源件、渲染图、审查记录与逐项复验结果。

直接运行请看[可运行工作流](workflow/README.md)。将图件正文与所选样图作为单独的任务输入。

## 执行顺序

1. **依据正文明确图意。** 写清读者应该看懂的对象、操作和关系。通用架构保留跨案例机制。先确定什么是实际输入、处理、输出或反馈，再选择能帮助读者识别这些角色的图形。
2. **读样图并建立整图方案。** 从正文提取框架部分及串行、并行、汇合和分流关系。按[作图 Skill 的检索规则](workflow/figure-design-skill.md#按串并行结构找样图)查用户知识库、随 Skill 提供的参照库及可用的论文搜索，并在首稿前选定主样图。先按实际图宽读整图构成，把样图的占位、阅读轴、分区和走线映射到正文关系，再规定颜色、框、字体、箭头和内部表达。画完后回到同一张样图复验。
3. **在同一会话完成独立审查和一次修改。** 审查先保留为独立记录，再进入制定方案与实际改图。按布局、样式、内容检查。样式单列配色、框形与描边、字体层级、箭头、内部图形五项。每项写出成图和样图位置、差异及结论。把同排、同列及跨列模块逐组核验。移动框后复查所有相关入线、出线和邻线。
4. **把审查结论写成绘图要求。** 每个需改项都要有样图目标、绘图动作和渲染后可定位的证据。字体列明各信息角色的字形、字重、字号比例和位置。箭头列明实际起止对象、箭身、箭头形状、线宽和线型。若样图靠位置对照表达关系，可在对应区域省掉箭头。保留差异时，记录它满足的具体技术或出版要求。
5. **按影响范围分流。** 一个局部样式问题可在源件上修订。若多项风格选择叠加后让整图偏离样图，先写整图方案，再从空白目录重画。计划应说明整图构图、视觉主次、必须保留的技术关系以及五项样式的实际改法。用原生可编辑对象完成绘制并渲染。
6. **新会话复验实际成图。** 给新会话同一张样图、已定的目标和新图。如果能读取，附上源件和 PDF。逐项确认目标是否落实、证据在哪、现在是否达标。样式差距、证据不足和需改项均要保留在记录中。通过后按报送或出版宽度核对小字、线型及净空。

## 在 DSH 中接入

- 通过 Codex App Server 的线程级 `developerInstructions` 明确参考图的作用，以及审查偏差必须进入改图方案。Skill 定义各类图的判断方法。Planner 将观察转成具体操作，流程程序检查审改交接和交付条件。
- 审查记录保存样图文件名、总体裁定、五项证据与单项状态。`pass` 表示通过，`local` 表示局部修改，`redesign` 表示整图重做，`unverified` 表示尚未核验。每项保留 `match`、`mismatch` 或 `unverified`。
- 改图计划的每项记录 `target`、`action`、`proof` 和 `change/retain`。已经发现偏差的项必须进入实际修改。重做时使用空白输出目录。审查、计划和本轮绘图用同一个会话。
- 每轮结束后用新会话进行复验。已有计划时，继续使用原样图和原目标。实际渲染里未达标、未落实或未核验的项阻断交付。格式字段齐全只说明报告可处理，视觉判断仍需图像证据。
- 分别记录「方案是否落实」「相对改前是否更接近样图」「是否达到交付标准」。三个判断有各自的证据。例如，小凹尾箭头已经绘制，若缩印后仍看不清方向，箭头画法可以判已落实，验收仍须标为需改。

## 跨图实测

三组从简化的合成草稿开始，各完成一轮真实重画，再由新会话独立复验。使用 DSH 调度 `gpt-6.2-sol`，App Server 接受了 `ultrafast` 会话设置。三组改后都被判在五项上更接近各自样图，均还有交付前待改项。

| 测试 | 复现出的样式变化 | 复审剩余问题 |
|---|---|---|
| 桥面缺陷分割 | 组件改用常规衬线字，采用细线和小凹尾箭头，以同场景呈现点框提示和分割叠加。 | 局部字距及箭头头部比例需调。 |
| 建筑能耗预测 | 圆角分区、梯形编码器、窄状态条和凹尾箭头进入可编辑成图。 | 预测器的内部计算表达仍弱，右侧结果图抢占重心。 |
| 双目深度与净空 | 等宽场景图与深度结果逐列配对，窄白缝分组，主图区由位置表达对应关系。 | 画内标签及底部解释区占比偏大。 |

结果说明这条链可以跨图复现有方向的样式变化。样本为合成起稿，未做有无机制的成图对照，也未验证复杂现稿能否在一轮内达标。

样图来源：[Segment Anything，ICCV 2023，图 1](https://openaccess.thecvf.com/content/ICCV2023/html/Kirillov_Segment_Anything_ICCV_2023_paper.html) · [Latent Diffusion，CVPR 2022，图 3](https://openaccess.thecvf.com/content/CVPR2022/html/Rombach_High-Resolution_Image_Synthesis_With_Latent_Diffusion_Models_CVPR_2022_paper.html) · [Depth Anything，CVPR 2024，图 1](https://openaccess.thecvf.com/content/CVPR2024/html/Yang_Depth_Anything_Unleashing_the_Power_of_Large-Scale_Unlabeled_Data_Capabilities_CVPR_2024_paper.html)
