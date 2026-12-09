# 按需绘图工具

个人流程由 [主技能](../SKILL.md)负责。CCFA 提供图型、图标和布局参考；Nature 提供
导出与专项检查。根据实际缺口取用，不顺序运行三套完整流程。

## 保留的 SciPilot 工具

来自原本地 SciPilot，源码提交 `43098ddb9e6a6d142218540c114f9ed38922fc42`，保留 [许可证](../resources/scipilot/LICENSE)。
脚本和相互引用的参考资料保持原目录关系，依赖见 [requirements](../resources/scipilot/requirements.txt)。

- [profile_data.py](../resources/scipilot/scripts/profile_data.py)：CSV/TSV/Excel 分组、缺失、分布和图型建议；先确认样本单位。
- [setup_style.py](../resources/scipilot/scripts/setup_style.py)：中英文字体与期刊样式；不得覆盖用户认可的配色和字号。
- [layout_tools.py](../resources/scipilot/scripts/layout_tools.py)：panel 标签和布局。
- [export_figure.py](../resources/scipilot/scripts/export_figure.py)：PDF/SVG/PNG/TIFF 和灰度预览；默认保留画布物理尺寸，`tight=True` 会裁切并改变最终尺寸。
- [visual_qa.py](../resources/scipilot/scripts/visual_qa.py)：预览、缺字、裁切、刻度重叠检查。
- [check_figure.py](../resources/scipilot/scripts/check_figure.py)：解码、双轴 DPI、PDF 嵌入图有效 DPI 与递归字体检查。`--strict` 对 FAIL 和 UNKNOWN 均返回非零；缺依赖属于未检查，PASS 只覆盖已实现项目。SVG 检查不验证全部视觉渲染，EPS 仅查头部并返回 UNKNOWN。

脚本 `--help` 展示准确参数；Python 导入时将上述 scripts 目录加入模块路径。
[数据剖析](../resources/scipilot/references/data_profiling.md)、[选图](../resources/scipilot/references/chart_selection.md)、
[图型陷阱](../resources/scipilot/references/viz_pitfalls.md)、[期刊规格](../resources/scipilot/references/journal_specs.md)、
[出版检查](../resources/scipilot/references/publication_checklist.md)、[视觉复核](../resources/scipilot/references/visual_review.md)、
[绘图配方](../resources/scipilot/references/plot_recipes.md)按需读取。
历史期刊规范不是当前官方政策；不能只凭脚本成功就宣称视觉验收完成。
灰度预览只检查明暗区分，不等于完整色觉缺陷模拟；统计剖析不是选检验或决定样本单位的依据。新增 PPT 双输出与原生检查见 [PPT 说明](editable-ppt.md)。

## 可选的外部工具

如果已安装 nature-figure，可调用其 PDF 文字、碰撞与面板对齐检查。独立安装本技能时，可以使用上方的 visual_qa.py 和 check_figure.py，并在论文版芯尺寸下人工复核导出图。
