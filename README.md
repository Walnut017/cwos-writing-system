# CWOS 中文写作思维系统

CWOS 是一个面向中文写作任务的 Codex Skill，帮助模型识别作者与读者、整理材料与证据、控制事实边界、选择文体和结构，并完成针对性的审校。

当前版本：**v1.2**。本版将 Obsidian 知识库检索纳入技能路由，并补充标题与正文的读者价值、事实状态和证据一致性检查。Obsidian 接入和验证边界见 [`references/Obsidian中文写作知识库接入.md`](references/Obsidian中文写作知识库接入.md)。

## 安装

在 Windows PowerShell 中，把仓库克隆到 Codex 的 Skills 目录：

```powershell
git clone https://github.com/Walnut017/cwos-writing-system.git "$env:USERPROFILE\.codex\skills\cwos-writing-system"
```

如果你的 Codex 使用自定义 `CODEX_HOME`，请把仓库放到该目录下的 `skills/cwos-writing-system`。安装后，按 Codex 的 Skill 使用方式调用 `cwos-writing-system`。

## 仓库内容

- `SKILL.md`：技能入口与执行规则。
- `references/`：任务路由、材料分析、结构、语言、文体、审校、案例、评测和版本说明。
- `scripts/validate_cwos.py`：技能包结构检查脚本。
- `tests/test_cases.jsonl`：CWOS 回归题目。
- `codex/AGENTS.md`：可选的 Codex 项目级指令模板。

## Obsidian 知识库

Obsidian 笔记不包含在本仓库中。只有当前 Codex 环境提供对应的只读连接器时，Skill 才能按任务检索相关笔记；GitHub 上的公开仓库本身不会连接本地 Vault，也不会把知识库写入模型。只读取当前任务需要的少量内容，不把笔记中的示例事实带入真实任务。未运行独立对照评测时，不把检索成功表述为写作质量提升。

本仓库是技能包的公开副本；外层开发目录中的构建基线、重复的历史导出和 ZIP 归档未纳入发布内容。
