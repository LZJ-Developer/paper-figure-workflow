# paper-figure-workflow

一个从参考论文图出发，用自己的数据绘制科研多面板图的中文 Codex skill。大幅改图时，先用真实数据做一个代表性 panel，确认科学问题、图型与可读性后，再扩展整图。交付包括绘图代码、可编辑的矢量图与预览。

## 安装

```sh
mkdir -p ~/.codex/skills
git clone https://github.com/guandu52-oss/paper-figure-workflow.git ~/.codex/skills/paper-figure-workflow
```

新开一个 Codex 对话，把参考图、源数据和现有绘图脚本交给它。例如：

> 用 $paper-figure-workflow 改这张模型比较图。先看参考图里的配对方式，用我的逐样本结果画 panel b。标清误差线的含义，按论文实际栏宽导出 PDF 和 PNG 给我看。

[工作流程](SKILL.md) · [面板规划](references/panel-planning.md) · [绘图工具与依赖](references/toolbox.md)

## 许可

原创工作流使用 [MIT 许可证](LICENSE)。随附的 SciPilot 工具与参考资料保留 [Haojae 的 MIT 许可证](resources/scipilot/LICENSE)。
