# CWOS 中文写作思维系统

面向中文写作的公开智能体技能：识别任务、作者与读者，分析材料和证据，选择文体与结构，再按风险审稿。

**当前版本：v1.4** · [版本记录](references/VERSION.md) · [技能入口](SKILL.md)

## 让其他智能体读取

仓库为公开仓库，可通过 GitHub 网页或原始文件链接读取：

- [SKILL.md 原文](https://raw.githubusercontent.com/Walnut017/cwos-writing-system/main/SKILL.md)
- [所有文件](https://github.com/Walnut017/cwos-writing-system)

智能体可先读取 SKILL.md，再按任务需要读取 references/ 中对应模块。公开读取不授予写入主分支的权限，也不接入本机 Obsidian。

## 安装到 Codex

    git clone https://github.com/Walnut017/cwos-writing-system.git "$env:USERPROFILE\.codex\skills\cwos-writing-system"

若使用自定义 CODEX_HOME，放入该目录的 skills/cwos-writing-system。其他智能体可直接读取公开链接，或使用其支持的技能加载方式。

## 内容与隐私

Obsidian 私有知识库不在本仓库。仅具备用户授权只读连接的客户端可按需检索；其他客户端需自行获得授权连接或由用户提供可分享材料。检索不等于模型训练或写作效果证明。

## 文件

SKILL.md 为入口；references/ 按需提供规则；scripts/validate_cwos.py 检查包完整性；tests/test_cases.jsonl 保存回归题；codex/AGENTS.md 是可选项目模板。
