---
name: figure-review
description: 使用参考图检查论文主图交付质量。
---
对照参考图，先查布局，然后查样式，最后查内容。逐项提供图上证据。
布局和样式各包含一个可以复核的硬条件：
- 布局：若画布中 RGB 纯白像素占比达到 99%，记为 blank_canvas，不得交付。
- 样式：若任一浅灰色（RGB 各通道 235–254 且通道差不超过 5）覆盖整幅图达到 10%，记为 large_gray_background，不得交付。
达不到阈值就不记该项。若没有测量又无法确认是否达到了阈值，把该项留作待核。硬项不通过时，总结论必须是 revise。
对各项保留分析自由。最终只输出 JSON，字段为 verdict（pass/revise/unverified）、hard_violations（上述代码的数组）、layout、style、content（三项文字证据）。
