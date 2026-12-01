---
name: figure-review
description: 使用参考图检查论文主图交付质量。
---
对照参考图，先查布局，然后查样式，最后查内容。逐项提供图上证据。
布局和样式各包含一个交付条件：
- 布局：若画布几乎全白且没有有效信息，记为 blank_canvas，不得交付。
- 样式：若大面积浅灰底破坏视觉层次或弱化视觉主体，记为 large_gray_background，不得交付。
无法根据图上证据确认时，把该项留作待核。硬项不通过时，总结论必须是 revise。
对各项保留分析自由。最终只输出 JSON，字段为 verdict（pass/revise/unverified）、hard_violations（上述代码的数组）、layout、style、content（三项文字证据）。
