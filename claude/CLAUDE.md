# CWOS Claude Code 项目模板（v3.0）

将本模板复制到项目根目录 `CLAUDE.md`（或合并到现有 `CLAUDE.md`），让 Claude Code 在中文写作任务中自动按 CWOS v3.0 双引擎工作。

## 技能调用顺序
1. 遇到中文起草、改写、去 AI 味精修、审稿、演讲稿、商业洞察、杂文评论、深度特稿或正式汇报时，加载已安装的 `cwos-writing-system` 技能（`~/.claude/skills/cwos-writing-system/SKILL.md` 或 `.claude/skills/cwos-writing-system/SKILL.md`）。
2. 先定写作域（域 A / B / C）与声音温度（`V1`–`V5`），按需读取对应模块，不要一次加载全部参考文档。
3. 发挥 Claude 对示例迁移的强项：表达类任务优先读取 `references/11_正反案例与修改示范.md` 对应一例与 `references/14_中文大师风范基因库.md` 中的 1 张基因卡；在 Pass 2 按 `references/15_多模型中文调校指南.md` 的 Claude 处方收紧柔化缓冲词（如“值得注意的是、某种程度上、或许”），增强汉语骨力。

## 不可触碰底线
- 事实边界（A/B/C/D）唯一遵循 `references/03_材料分析与立意方法.md`；冲突裁决唯一遵循 `references/02_中文写作思维总纲.md`。
- 不覆盖用户原稿；不虚构数据、引文、成果与人物心理；不替署名人越权承诺。
- 若已配置授权的私人中文写作知识库只读 MCP，按 `references/Obsidian中文写作知识库接入.md` 精准取 2–6 张卡，只迁方法不迁原句与私人案例。

## 交付前校验
- 条件允许时运行 `python scripts/lint_draft.py <draft> --profile <formal|speech|commentary|narrative>` 检查合规词与 AI 味指纹。
- 仅报告真实执行过的核验结果。
