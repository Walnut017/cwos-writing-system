# CWOS 中文写作思维系统（v3.0 双引擎版）

面向开源与商业 AI Agent 的公开中文写作技能包：**守界引擎（事实、证据、权限下限）× 文气引擎（中文技法、大师风范与活人感上限）**，以 `npx` 一键接入 Codex、Claude Code、Google Antigravity、WorkBuddy、OpenCode、Qwen-Code 等主流 Agent，并适配 DeepSeek、通义千问、GPT、Claude、Gemini 五大底座模型。

**当前版本：v3.0.1** · [版本记录](references/VERSION.md) · [技能入口](SKILL.md) · [WorkBuddy 与多模型接入指南](workbuddy/SKILL_GUIDE.md)

## 核心能力与优先覆盖

CWOS v3.0 全面覆盖中文实用与表达写作，按优先级深度打磨最易写出“AI 机械感”的三大高阶文体，同时完整保留原有高合规公文/申报/汇报底座：

1. **P1｜高层演讲与商业洞察**：破冰现场切口、反命题真判断、算真账的商业取舍、面向耳朵的口语声气。
2. **P2｜思想评论与杂文**：立靶剥笋章法、拒绝对话两头堵、最强反方交锋、冷峻克制的短句骨力。
3. **P3｜公众号深度特稿与叙事**：双线剪辑、器物起兴、零脑补的动作白描与克制留白收束。
4. **底座｜正式公文、申报、监管与专业汇报**：A/B/C/D 四级事实边界、七道交付门、OCR 原件核对、国标与授权控制。

核心机制采用**三遍双帽解耦流**：`Pass 1 骨架与证据（审稿官帽）→ Pass 2 文气雕刻与去 AI 味（老编辑帽）→ Pass 3 事实回溯复核`，旨在缓解“一讲严谨就变官腔、一讲文采就爱瞎编”的问题；实际效果仍需结合任务评测。

---

## 用 npx 安装（全开源 Agent 支持）

需要 Node.js（>= 18）和 npm。仓库根目录即为 `cwos-writing-system` 技能包，提供两种 `npx` 安装方式：

### 方式 A｜Vercel Skills CLI（Codex / Claude Code / Antigravity / Cursor / OpenCode）

```bash
# Codex（全局）
npx --yes skills@latest add Walnut017/cwos-writing-system --skill cwos-writing-system --agent codex --global --copy --yes

# Claude Code（全局）
npx --yes skills@latest add Walnut017/cwos-writing-system --skill cwos-writing-system --agent claude-code --global --copy --yes

# Google Antigravity（全局）
npx --yes skills@latest add Walnut017/cwos-writing-system --skill cwos-writing-system --agent antigravity --global --copy --yes

# 同时安装到当前项目供多个 Agent 共用
npx --yes skills@latest add Walnut017/cwos-writing-system --skill cwos-writing-system --agent codex claude-code antigravity --copy --yes
```

### 方式 B｜内置零依赖跨 Agent 安装器（原生支持 WorkBuddy / CodeBuddy / Qwen-Code / OpenCode / Cline）

```bash
# 安装到 WorkBuddy 全局目录（~/.workbuddy/skills/cwos-writing-system/）
npx --yes github:Walnut017/cwos-writing-system --agent workbuddy --global

# 一条命令全局安装到 Codex + Claude Code + WorkBuddy + Antigravity
npx --yes github:Walnut017/cwos-writing-system --agent codex,claude-code,workbuddy,antigravity --global

# 仅安装到当前项目工作区
npx --yes github:Walnut017/cwos-writing-system --agent workbuddy,claude-code --project

# 预览安装路径（不落盘）或列出全部支持的 Agent
npx --yes github:Walnut017/cwos-writing-system --agent all --dry-run
npx --yes github:Walnut017/cwos-writing-system --list
```

安装器更新已有技能时会先将旧目录备份到技能扫描树之外（全局模式默认 `~/.cwos-backups/`，项目模式默认系统临时目录，避免被 Agent 递归误载为重复技能），随后干净替换目标目录以清除过时旧文件；Codex 内置安装器使用 `CODEX_HOME/skills`（默认 `~/.codex/skills`），与 Vercel Skills CLI 的 `~/.agents/skills` 目录可能不同。安装后请在新对话中检查技能是否加载；在 Antigravity 中可通过 `/cwos-writing-system` 显式触发，CLI 中可运行 `/skills reload`；Codex 与 Claude Code 项目可分别复用 [codex/AGENTS.md](codex/AGENTS.md) 与 [claude/CLAUDE.md](claude/CLAUDE.md)。

---

## 适配五大底座模型

在开源 Agent 背后挂载不同大模型时，CWOS 通过 [references/15_多模型中文调校指南.md](references/15_多模型中文调校指南.md) 对症调校各自高频病灶：

- **DeepSeek（V3/R1）**：控油降噪，抑制过度比喻与“不是……而是……”顿悟套句。
- **通义千问（Qwen）**：破除“首先/其次/综上所述”公文壳，强化反命题立意与具体动作。
- **GPT（4o/5/Codex）**：去英文翻译腔与无意义 Markdown 加粗列表，恢复汉语意合流水句。
- **Claude（Sonnet/Opus）**：以三阶显微案例驱动迁移，削减“值得注意的是/某种程度上”等柔化缓冲词。
- **Gemini（2.5/3/4）**：用大窗口核验长材料与原图，成稿严守减法原则并拉大长短句起伏。

---

## 打通私人中文写作知识库（养料机制）

本公开仓库**不包含**私人 Obsidian 知识库，也不会自动连接本机笔记。若你拥有自己的中文写作知识库，支持两条安全养料通道：

1. **运行时按需采蜜**：客户端配置只读 MCP 工具后，按 [references/Obsidian中文写作知识库接入.md](references/Obsidian中文写作知识库接入.md) 中的 P1/P2/P3 采蜜表动态取 2–6 张卡，只迁方法不迁原文与私人案例。
2. **离线安全蒸馏入仓**：按 [references/16_知识库养料蒸馏与脱敏协议.md](references/16_知识库养料蒸馏与脱敏协议.md) 把实战好用的方法剥壳抽筋、用原创虚构材料重写三阶案例后沉淀进公开版，并用 `scripts/check_public_hygiene.py` 排查常见泄露模式，并由人工审阅全部待提交内容。

---

## 工程校验与评测脚本

- `python scripts/lint_draft.py <draft> --profile <formal|speech|commentary|narrative>`：确定性双层体检（合规风险词 + 口径 + AI 味指纹 + 句长节奏波形 + 套路起收预警），**只提示、绝不自动改写正文**。
- `python scripts/eval_check.py <results.jsonl> --variants A,B`（或 `A,B,C`）：校验匿名盲评记录，支持 v3.0 七维加权百分制（含 `voice` 活人感子分）及旧版四维兼容汇总。
- `python scripts/check_public_hygiene.py`：发版前脱敏闸门，扫描 Obsidian 双链、本机绝对路径与私密泄漏风险。
- `python scripts/validate_cwos.py`：校验技能包完整结构、跨平台字节与行数限制及 45 道回归测试题（见 [references/12_模型能力测试题.md](references/12_模型能力测试题.md)）。
