# CWOS Codex 项目模板（v3.0）

适用于包含中文写作、高层演讲、商业洞察、思想评论、公众号深度特稿、申报汇报或正式发布的项目。需要时复制或合并到项目根目录 `AGENTS.md`，再补充该项目的专属事实、模板、审批和保密要求。

## 使用规则
- 写作任务先读已安装的 `cwos-writing-system/SKILL.md`，先定写作域（域 A 守界 / 域 B 协同 / 域 C 文气）与声音温度（`V1`–`V5`），按任务路由只读相关模块。
- 冲突优先级唯一来源：`references/02_中文写作思维总纲.md`。
- 事实等级（A/B/C/D）唯一来源：`references/03_材料分析与立意方法.md`。
- 中长文与高要求表达稿件按 `references/08_写作执行工作流.md` 执行三遍双帽流（Pass 1 骨架证据 → Pass 2 老编辑去 AI 味雕刻 → Pass 3 事实回溯复核），并按底层模型查阅 `references/15_多模型中文调校指南.md`。

## 项目约束
- 用户源文件默认只读；按指定位置输出新版本，不覆盖原稿，除非用户明确要求。
- 项目私有事实留在项目材料中，绝不回写到通用 CWOS 技能目录。
- 识别最新获批版本；保留必填项、正式模板、字段顺序、编码与文件名约束。
- 纯语言润色严守原文事实、结论、结构与范围；只要求审稿诊断时，不越权交付整篇重写。

## 交付检查
- 核对实际输出文件、来源、口径、标题兑现、授权边界及活人感；可用时运行 `python scripts/lint_draft.py <file> --profile <formal|speech|commentary|narrative>`。
- 修改 CWOS 技能包后，从技能目录运行 `python scripts/validate_cwos.py` 与 `python scripts/check_public_hygiene.py`。未运行的检查绝不宣称已通过。
