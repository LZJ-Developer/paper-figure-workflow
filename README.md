# paper-figure-workflow

用真实研究结果制作论文图，支持协作选图、整图拼版与可编辑 PPT。围绕读者应形成的判断，按八步完成一张主图。

**明确卖点 → 寻找期刊参考 → 忠实复刻 → 验收复刻质量 → 替换科研内容 → 有依据地创新 → 组合主图 → Reader-First 验收**

| Original · 期刊原图 | Replica · 版式复刻 | Adaptation · 课题适配 |
| --- | --- | --- |
| 看懂原文如何组织比较 | 同尺度检查构图、字形、线宽、配色、图例和留白 | 复用验收后的布局，换入真实数据、操作或示意关系 |

版式尽量 1:1。先对照左、中两栏，复刻通过后再用同一模板接入真实数据。复杂科研素材可在许可范围内用于中栏的内部版式验证。参考不合适就继续找，避免画完项目图才补出处。

每图沿用一份 `FigX-comparison.pdf`，末页从右栏组装推荐主图，配套可编辑 PPTX。用独立 Agent [盲读](references/panel-planning.md#独立盲读)，检验陌生读者能否看懂研究操作与科学价值。

详见[主技能](SKILL.md)、[复刻验收](references/reference-first.md#版式复刻与验收)和 [PPT 编辑能力边界](references/editable-ppt.md)。

这是 [guandu52-oss/paper-figure-workflow](https://github.com/guandu52-oss/paper-figure-workflow) 的个人 fork，保留上游历史与许可证。参考调研、PPT 素材边界与绘图工具修复见当前技能及代码。

**共同选图**时，每个候选先对照具体期刊 panel，再用项目证据独立重绘。所有有效候选汇入同一份 PDF 的组合页，推荐整图放在末页，作者和合作者决定取舍。详见[选图与核验](references/panel-planning.md)。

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
