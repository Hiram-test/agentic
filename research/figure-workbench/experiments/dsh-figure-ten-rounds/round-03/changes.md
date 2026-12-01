# 第 3/10 轮交接

**可交付。** 保留原稿四范式的 2×2 组织、(a)、(b) 及 (c) 的骨料流程。单页为 150 × 98 mm，按成图宽度复核了标签、箭头和两条分支。工程对象和曲线均为自绘示意，文字、形状和连接线可逐对象编辑，同一技术单元采用 PowerPoint 原生组合。

- **(c) 交通荷载生成。** 参照 *Segment Anything* 图 1 的输入、操作与结果对应，将观测轨迹接入 “Fit model”，用向下箭头衔接 “Simulate traffic”，再指向 “Simulated load history”。按正文第 34–36 段区分标定和仿真。 [Segment Anything 图 1](https://arxiv.org/html/2304.02643)
- **(d) 猫道调度与规范核查。** 参照 *Latent Diffusion* 图 3 的条件分支和可循路径，将图纸接入 Agent，由其设置参数化几何。规范分支分别进入荷载组合和规范核查，组合与几何共同进入分析，挠度响应进入规范核查。通过时输出已核查猫道，失败则回到 Agent 更新几何并重算。依据正文第 43、48 段，挠度为图中选用的响应示例。 [Latent Diffusion 图 3](https://arxiv.org/html/2112.10752)

运行 `python round-03/draw.py`（依赖 `python-pptx`）会在脚本同目录生成 `figure.pptx`。
