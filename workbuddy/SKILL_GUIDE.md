# WorkBuddy 与开源 Agent 接入指南（DeepSeek / 千问 / GPT / Claude / Gemini）

WorkBuddy（及 CodeBuddy、OpenCode、Cline、Qwen-Code 等开源 Agent）支持标准 `SKILL.md` 技能目录，并允许自由切换底层大模型（DeepSeek、通义千问、GPT、Claude、Gemini）。本指南说明如何以 `npx` 一键安装 CWOS v3.0，并让不同底座模型都稳定输出有“活人感”的高阶中文。

## 一、用 npx 安装到 WorkBuddy / 开源 Agent

### 方式 1｜直接用仓库内置的跨 Agent 安装器（推荐，原生支持 WorkBuddy）

```bash
# 全局安装到 WorkBuddy（~/.workbuddy/skills/cwos-writing-system/）
npx --yes github:Walnut017/cwos-writing-system --agent workbuddy --global

# 一次全局安装到 Codex + Claude Code + WorkBuddy + Antigravity
npx --yes github:Walnut017/cwos-writing-system --agent codex,claude-code,workbuddy,antigravity --global

# 仅安装到当前项目工作区（.workbuddy/skills/cwos-writing-system/）
npx --yes github:Walnut017/cwos-writing-system --agent workbuddy --project

# 查看全部支持的开源 Agent 及对应目录（含 opencode、cline、qwen-code、cursor、codebuddy）
npx --yes github:Walnut017/cwos-writing-system --list
```

### 方式 2｜通过 Vercel Skills CLI（通用 `.agents/skills/` 生态）

```bash
npx --yes skills@latest add Walnut017/cwos-writing-system --skill cwos-writing-system --agent codex claude-code antigravity --global --copy --yes
```

## 二、在开源 Agent 中挂载不同底层模型时的推荐用法

在 WorkBuddy 等支持多模型切换的 Agent 里调用本技能时，只需在写作指令末尾补一句当前模型提示，Agent 就会自动按 `references/15_多模型中文调校指南.md` 执行对应去病动作：

- **使用 DeepSeek（V3/R1）时**：提醒按 `15` 的 DeepSeek 处方控油，限制比喻密度与“不是……而是……”句型，压住过度顿悟腔。
- **使用通义千问（Qwen）时**：提醒按 `15` 的千问处方破除“首先/其次/综上所述”公文壳，强化反命题立意与具体动作。
- **使用 GPT 系列时**：提醒按 `15` 的 GPT 处方禁用正文无意义加粗列表，把长定语劈成汉语流水句。
- **使用 Claude 系列时**：提醒优先读 `11_正反案例与修改示范.md` 对应三阶案例，并削掉“值得注意的是/某种程度上”等缓冲词。
- **使用 Gemini 系列时**：提醒利用长上下文读全材料，但在成稿时严格做减法，只聚焦 1 条核心矛盾并拉大句长起伏。

## 三、后续打通私人中文写作知识库（养料接入）

若你在 WorkBuddy / Claude Code / Codex / Antigravity 中额外配置了私人中文写作知识库的只读 MCP 服务（提供 `get_writing_entry`、`list_writing_knowledge`、`search_writing_knowledge`、`read_writing_note`）：

1. **写作时自动采蜜**：Agent 会按 `references/Obsidian中文写作知识库接入.md` 的 P1/P2/P3 采蜜表动态取 2–6 张方法卡辅助构思与润色；
2. **定期反哺公开版**：当你发现某几张卡片实战极佳，可按 `references/16_知识库养料蒸馏与脱敏协议.md` 剥离私密信息、用原创案例重写后合入公开仓库，并运行 `python scripts/check_public_hygiene.py` 确保 0 泄密。
