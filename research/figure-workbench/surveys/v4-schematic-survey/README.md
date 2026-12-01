# V4 主图小示意调研和生成源码

[已整理的案例和原图链接](../../../../release/figure-knowledge-base-v4/SCHEMATIC-REFERENCES.md)包含精选的 12 个案例。这里保留案例数据、操作规则、候选来源、开放许可核验和 PDF 生成器。

| 文件 | 用途 |
| --- | --- |
| [cases.json](cases.json) | 原图编号、出处、裁图区域、许可及适用条件 |
| [rules.json](rules.json) | 七条可复用规则及对应案例 |
| [fetch.py](fetch.py) | 从出版方或作者公开版获取构建素材。加 `--all-candidates` 可取调研中的其他候选图。 |
| [license-check.py](license-check.py) | 查询 Crossref 的出版版本许可字段。图注和第三方权利以出版物为准。 |
| [build.py](build.py) | 生成补充 PDF、原图索引和完整 V4 PDF |

以下命令从仓库根目录运行。

```sh
python3 -m pip install -r research/figure-workbench/surveys/v4-schematic-survey/requirements.txt
python3 release/figure-knowledge-base-v4/restore.py
python3 research/figure-workbench/surveys/v4-schematic-survey/fetch.py
python3 research/figure-workbench/surveys/v4-schematic-survey/build.py \
  --base-pdf release/figure-knowledge-base-v4/figure-knowledge-base-v4.pdf
```

生成物在本目录的 `deliverables/`。已有补充 PDF 的情况下，从[发布目录](../../../../release/figure-knowledge-base-v4/README.md)可直接合并，无须重新联网取图。
