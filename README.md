# CWOS 中文写作思维系统

面向中文写作的公开智能体技能：识别任务、作者与读者，分析证据，选择文体与结构，并按风险审稿。

**当前版本：v2.0.1** · [版本记录](references/VERSION.md) · [技能入口](SKILL.md)

## 用 npx 安装

需要 Node.js 和 npm。仓库根目录就是 `cwos-writing-system` 技能包，可用 [Vercel Skills CLI](https://github.com/vercel-labs/skills) 安装到 Codex 或 Google Antigravity。

### Codex（所有项目可用）

```bash
npx --yes skills@latest add Walnut017/cwos-writing-system --skill cwos-writing-system --agent codex --global --copy --yes
```

Skills CLI 将技能安装到 Codex 的全局技能目录 `~/.agents/skills/cwos-writing-system/`。

### Google Antigravity（所有工作区可用）

```bash
npx --yes skills@latest add Walnut017/cwos-writing-system --skill cwos-writing-system --agent antigravity --global --copy --yes
```

技能会复制到 Antigravity App、IDE 和 CLI 共用的全局目录 `~/.gemini/config/skills/cwos-writing-system/`。`--copy` 会在 Antigravity 目录写入真实文件。

### 仅安装到当前项目

移除 `--global` 并同时指定两个智能体，即可把技能安装到当前项目供它们共用：

```bash
npx --yes skills@latest add Walnut017/cwos-writing-system --skill cwos-writing-system --agent codex --agent antigravity --copy --yes
```

安装后在 Antigravity 新开对话；运行中的 Antigravity CLI 可输入 `/skills reload`。可在消息框输入 `/cwos-writing-system` 手动调用；App 中可从 Agent 侧栏的 Customizations 查看已加载的技能。详见 [Antigravity Agent Skills 文档](https://antigravity.google/docs/skills)。

## 让其他智能体读取

[技能入口](https://raw.githubusercontent.com/Walnut017/cwos-writing-system/main/SKILL.md)及其 `references/` 资料公开可读。智能体先读 `SKILL.md`，再按任务读取相对该文件所在技能目录的参考资料。

本仓库不包含私人 Obsidian 知识库，也不会自动连接它。只有具备用户授权只读连接的客户端，才能按需检索该知识库；检索不等于模型训练或写作效果证明。

`scripts/lint_draft.py` 对草稿作确定性检查并只提示、不改写；`scripts/eval_check.py` 校验匿名评分记录格式并汇总；`scripts/validate_cwos.py` 检查包结构和跨平台文件限制。见 [references/12_模型能力测试题.md](references/12_模型能力测试题.md) 与各脚本帮助。

