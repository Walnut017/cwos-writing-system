# CWOS 中文写作思维系统

面向中文写作的公开智能体技能：识别任务、作者与读者，分析证据，选择文体与结构，并按风险审稿。

**当前版本：v2.1** · [版本记录](references/VERSION.md) · [技能入口](SKILL.md)

## 让其他智能体读取

本仓库公开，可通过网页或原始文件链接读取：
- [SKILL.md 原文](https://raw.githubusercontent.com/Walnut017/cwos-writing-system/main/SKILL.md)
- [完整仓库](https://github.com/Walnut017/cwos-writing-system)

智能体先读 SKILL.md，再按任务读取 references/。公开读取不授予写入主分支的权限，也不接入本机 Obsidian。

## 安装到 Codex

    git clone https://github.com/Walnut017/cwos-writing-system.git "$env:USERPROFILE\.codex\skills\cwos-writing-system"

若使用自定义 CODEX_HOME，放入该目录下的 skills/cwos-writing-system。其他智能体可直接读取公开链接，或使用其支持的技能加载方式。

## 私人知识库与工具
Obsidian 不在仓库中。仅具备用户授权只读连接的客户端可按需检索。检索不等于模型训练或写作效果证明。

scripts/lint_draft.py 对草稿作确定性检查并只提示，不改写；scripts/eval_check.py 校验匿名评分记录格式并汇总；scripts/validate_cwos.py 检查包结构。见 references/12 与各脚本帮助。

## 写作与评测

需要提炼亮点时，可指定目标读者；局部改稿可注明哪些段落逐字保留。给定同一素材，可分别生成公众号导语、海报主副标题和限时口播。完整示例见 [成稿对照](references/11_正反案例与修改示范.md)。

[发题本](tests/test_cases.jsonl)只给模型任务及材料，[评审要点](tests/rubrics.jsonl)单独使用。A/B 两组和 A/B/C 三组均可按[盲评协议](references/12_模型能力测试题.md)评测。维护后运行：

    python scripts/validate_cwos.py
    python -m unittest discover -s tests
