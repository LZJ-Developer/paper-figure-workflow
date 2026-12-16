# paper-figure-workflow

一个从参考论文图出发，用自身数据绘制期刊图并交付可编辑 PPT 的中文 Codex skill。PPT 中文字、数据与简单结构为原生对象；照片、显微图和复杂插画直接插入 PNG/JPG，禁止转形状，仅简单图标允许图像矢量化。本地个人版保留上游七步流程：读基线 → 调研参考 → 结构描述与数据核验 → 代码样稿 → 整图 → 渲染对照修订 → 双格式交付。大幅改图先做代表性 panel 自检，已授权完成整图时继续推进。详见 [主技能](SKILL.md) 与 [PPT 编辑能力边界](references/editable-ppt.md)。

这是 [guandu52-oss/paper-figure-workflow](https://github.com/guandu52-oss/paper-figure-workflow) 的个人 fork，保留上游历史与许可证。参考调研、PPT 素材边界与绘图工具修复见当前技能及代码。

**共同选图**时，每个候选先对照具体期刊 panel，再用项目证据独立重绘。所有候选汇入同一份 PDF 的末页整图，作者和合作者决定取舍。详见[选图与核验](references/panel-planning.md)。

> 用 $paper-figure-workflow 继续完善 Fig. 1。先做加法，把不同论文的构图用到合适的候选中。保留相近方案和已保存的勾选，更新同一份选图册。

> 先解释参考图的图形关系表达了什么，再说明它如何支撑我们的贡献。允许改变局部图的数量和顺序，区分实机操作与脚本重绘。若一个对照只有显眼的数字差异，先检查它能否回答论文的问题。

## 安装

```sh
mkdir -p ~/.codex/skills
git clone https://github.com/LZJ-Developer/paper-figure-workflow.git ~/.codex/skills/paper-figure-workflow
```

新开一个 Codex 对话，把参考图、源数据和现有绘图脚本交给它。例如：

> 用 $paper-figure-workflow 改这张模型比较图。先看参考图里的配对方式，用我的逐样本结果画 panel b。标清误差线的含义，按论文实际栏宽导出 PDF 和 PNG 给我看。

[工作流程](SKILL.md) · [面板规划](references/panel-planning.md) · [绘图工具与依赖](references/toolbox.md)

## 本地验证

使用隔离的 Python 环境，在仓库根目录运行：

```sh
python -m pip install -r resources/scipilot/requirements.txt
python -m unittest discover -s tests -v
```

回归测试覆盖选图册中的候选复用、重排与勾选保留，以及数据剖析、无效文件与缺解析依赖、PDF 字体、有效 DPI、导出尺寸和灰度预览等已复现问题。PPT 双输出示例及运行依赖见 [PPT 交付说明](references/editable-ppt.md)；示例使用合成数据，仅用于验证技术路径。原生 PowerPoint 打开、编辑、保存重开和视觉核验仍需在目标环境执行。仓库不配置 CI。

## 许可

原创工作流使用 [MIT 许可证](LICENSE)。随附的 SciPilot 工具与参考资料保留 [Haojae 的 MIT 许可证](resources/scipilot/LICENSE)。
