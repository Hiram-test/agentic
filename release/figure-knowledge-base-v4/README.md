# 科研论文作图知识库 v4

原件包含对象表达、配色与样式、容器索引，以及 71 张论文样图。保留原 PDF 字节、内部链接与文献出处。此目录分段存放，未压缩或修改原件。

下载仓库并进入此目录，运行：

```sh
python3 restore.py
```

生成 `figure-knowledge-base-v4.pdf`（38,849,368 字节）。脚本验证所有分段及原件 SHA-256：

`7f83bea6dc635152c44a02025f949558c2760300fc7129bd89b6afc5688f8a15`

论文原图仅作学术视觉参考；引用或再用按原出版物许可执行。

## V4 补充 · 框架主图的小示意

[画法与原图索引](SCHEMATIC-REFERENCES.md)收录 7 条操作规则与 12 个来自库外论文的案例。[补充 PDF](figure-knowledge-base-v4-schematics.pdf)含 6 幅带许可的原图及全部案例出处。可直接阅读补充 PDF，也可在装有 PyMuPDF 的环境中生成含补充内容的完整 V4。

```sh
python3 -m pip install pymupdf
python3 restore.py --with-schematics
```

合并版文件名为 `figure-knowledge-base-v4-expanded.pdf`。新章节为第 82–90 页，原有页码仍可用于查找。将合并版作为作图工作流的 V4 知识库输入即可。

补充章节的采样数据、构建脚本和复现命令见[调研与源码](../../research/figure-workbench/surveys/v4-schematic-survey/README.md)。
