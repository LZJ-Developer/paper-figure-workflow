# 本地改造依据

在 paper-figure-workflow 上游 `9fb4bb8e76661f595610f8274ccdc7b42dc918c0` 的七步流程上增补，保留原有许可。以下为 2026-12-09 查看具体 skill 后的取舍；没有安装或执行这些外部 agent 框架，也不复制其实现代码。

| 来源 | 采纳的具体方法 | 不作为默认要求 |
| --- | --- | --- |
| [NaturePanelForge](https://github.com/littlepeachs/NaturePanelForge/blob/0ca0c91267b9e8260b959bfa4be659030dd9a5b7/skills/codex-panel-reproduce/SKILL.md) | 单 panel 重建可执行代码，渲染后对着 target 修订 | 完整 Forge 依赖、特定模型调用、先复刻全部原论文数据 |
| [Chart Specification](https://github.com/ndpvt-web/arxiv-claude-skills/blob/2b072f838cf0d532ea6a2d779433d32d7f05b93c/skills/chart-specification-structural-representations/SKILL.md) | 先记录结构/数据映射，再生成代码；减少语义与数值混淆 | 强制 JSON 框架；把估读值当真实结果。它本身未提供完整强制渲染修订环 |
| [plot-from-image](https://github.com/Trae1ounG/paper-plot-skills/blob/cde5e8486b3511d7819d54cc569df5d5636aa91a/plot-from-image/SKILL.md) | 测量比例、字体、坐标、图例；write/run/compare/fix/re-run | 为复现外观默认平滑数据；自动沿用任意预设风格 |
| [FigMirror](https://github.com/VILA-Lab/FigMirror/blob/11631cc31a3ff9f39e0db661c8e08eb480489803/.codex/skills/figmirror/SKILL.md) | 参考风格与自身数据分离；保留项清单；整体与细节对照 | 固定多 agent 编排、多轮强制审查、反复确认已授权步骤 |
| [figura](https://github.com/chrischoy/figura/tree/5d4e988d7c8b404273d0e82d8ec623feba03a53a) / [tikz-diagrams-skill](https://github.com/Patrick-Healy/tikz-diagrams-skill/tree/110de23addf3b91029528b13b53dda836a59e29b) | render/compile → view → fix 的后半程 | 把 TikZ 源码可编辑等同于 PPT 对象可编辑 |

用户项目的 FIGURES.md 与 nature-panel-forge、figure-style、figure-composer、spatial-omics 也已查阅：采纳期刊优先、小脚本、参考先行、标签经济性、按需拼版；空间坐标/比例尺规则仅用于空间任务。不继承特定项目的实验数字、资产授权、固定 panel 数、固定 Nature Methods 排版或 PNG 拼版输出。

academic-figure-skill 在本次作为用户提供的手册线索，未完成独立逐条核验，不能把它列为已验证实现。当前本地 SciPilot 手册继续按需使用，期刊规格以目标期刊当前官方要求为准。

后续素材边界参考本机 `nature-image2ppt`（nature-skills 0.1.0）的 `SKILL.md`、`references/object-routing.md` 和 `references/assets-provenance-contract.md`：简单结构采用原生对象，复杂局部视觉保留图片，文字和结构分离。用户进一步明确的约束优先：照片、显微图、复杂插画直接插入 PNG/JPG，禁止转 PPT 形状，仅简单图标允许图像矢量化。这些素材规则不要求引入 image2ppt 的整套重建状态机，也不要求重新生成已有图片。
