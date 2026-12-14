#!/usr/bin/env python3
"""Flag deterministic compliance and AI-slop/human-voice draft issues without rewriting text."""

from __future__ import annotations

import argparse
import re
import statistics
import sys
from pathlib import Path

PLACEHOLDER = re.compile(
    r"\[(?:待核|待确认|待补充|待审批确认)(?:[:：][^\]]*)?\]"
    r"|\b(?:TODO|TBD|FIXME|XXX)\b|待补充"
)
RISK_TERMS = (
    "保证", "确保", "全面实现", "行业领先", "行业第一",
    "显著提升", "显著降低", "零风险", "彻底解决",
)
PERCENT_CHANGE = re.compile(
    r"(?:下降|减少|降低|增加|上升|增长|提高|提升)[^。\n]{0,12}\d+(?:\.\d+)?\s*%"
)
HAS_BASE = re.compile(r"基期|基线|相比|相较|同比|环比|较上期|百分点")

# Tier-1 high-risk AI / bureaucratic clichés (warn on any occurrence in expressive/general profiles)
TIER1_AI_PATTERNS = (
    (re.compile(r"综上所述|总而言之"), "套路总结壳（综上所述/总而言之）"),
    (re.compile(r"值得注意的是|值得指出的是|不可否认的是"), "翻译腔过渡垫词（值得注意的是/不可否认的是）"),
    (re.compile(r"是一把双刃剑"), "两头堵套话（是一把双刃剑）"),
    (re.compile(r"不仅是一次[^。\n]{1,18}更是一场"), "播音腔升华句型（不仅是一次……更是一场……）"),
    (re.compile(r"谱写新篇|注入强劲动能|凝心聚力|高质量发展新篇章"), "空洞宣传口号"),
    (re.compile(r"展望未来"), "套路展望收尾（展望未来）"),
)

# Tier-2 overuse patterns (warn when repeated beyond profile threshold)
TIER2_OVERUSE_PATTERNS = (
    (re.compile(r"不是[^，。\n]{1,20}而是"), "“不是……而是……”对称句"),
    (re.compile(r"不仅[^，。\n]{1,20}更"), "“不仅……更……”递进套句"),
    (re.compile(r"一方面[^。\n]{1,28}另一方面"), "“一方面……另一方面……”对称壳"),
    (re.compile(r"赋能|抓手|闭环|底层逻辑"), "抽象黑话词（赋能/抓手/闭环/底层逻辑）"),
    (re.compile(r"某种意义上|悄然|时代的褶皱|手术刀"), "高频 AI 隐喻/缓冲词"),
)

OPENING_CLICHE = re.compile(
    r"^(?:近年来|随着[^，。\n]{2,20}(?:快速发展|深入推进|不断发展)|在当今[^，。\n]{2,18}(?:时代|背景下)|在[^，。\n]{2,18}的大背景下)"
)
CLOSING_CLICHE = re.compile(
    r"(?:综上所述|总而言之|展望未来|让我们携手|必将迎来更加|不仅是一次[^。\n]{1,16}更是一场)"
)
VERB_INFLATION = re.compile(
    r"(?:进行|开展|实现|推进|发挥)[^，。；\n]{0,10}(?:探讨|分析|跃升|支撑作用|重要意义|有序开展)"
)
BOLD_BULLET_LINE = re.compile(r"^\s*[-*•]\s+\*\*[^*\n]{1,24}(?:[：:]\*\*|\*\*[：:])")
SENTENCE_SPLIT = re.compile(r"[。！？!?；;\n]+")

PROFILES = ("general", "formal", "speech", "commentary", "narrative")


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _strip_headings(text: str) -> str:
    lines = [
        line for line in text.splitlines()
        if not re.match(r"^\s{0,3}#{1,6}\s+", line)
    ]
    return "\n".join(lines)


def _extract_sentences(body: str) -> list[str]:
    cleaned = re.sub(r"^\s*[-*•]\s+", "", body, flags=re.M)
    cleaned = cleaned.replace("**", "")
    parts = [s.strip() for s in SENTENCE_SPLIT.split(cleaned) if len(s.strip()) >= 3]
    return parts


def inspect_text(
    text: str,
    *,
    profile: str = "general",
    min_chars: int | None = None,
    max_chars: int | None = None,
    max_paragraph_chars: int | None = None,
    required_headings: list[str] | None = None,
    check_heading_order: bool = False,
) -> tuple[list[str], list[str], dict[str, int | float]]:
    text = text.lstrip("\ufeff")
    errors: list[str] = []
    warnings: list[str] = []
    char_count = len(text)

    if min_chars is not None and char_count < min_chars:
        errors.append(f"正文字符数 {char_count} 小于下限 {min_chars}")
    if max_chars is not None and char_count > max_chars:
        errors.append(f"正文字符数 {char_count} 超过上限 {max_chars}")

    paragraphs = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if max_paragraph_chars is not None:
        for index, paragraph in enumerate(paragraphs, 1):
            size = len(paragraph.strip())
            if size > max_paragraph_chars:
                warnings.append(f"第 {index} 段有 {size} 字符，超过提示值 {max_paragraph_chars}")

    headings = [line.strip() for line in text.splitlines() if re.match(r"^\s{0,3}#{1,6}\s+", line)]
    heading_positions: list[int] = []
    for required in required_headings or []:
        pattern = re.compile(r"^\s{0,3}#{1,6}\s+" + re.escape(required) + r"\s*#*\s*$", re.M)
        match = pattern.search(text)
        if not match:
            errors.append(f"缺少必需标题：{required}")
        else:
            heading_positions.append(match.start())
    if check_heading_order and heading_positions != sorted(heading_positions):
        errors.append("必需标题的顺序不符合给定顺序")

    placeholder_count = 0
    for match in PLACEHOLDER.finditer(text):
        placeholder_count += 1
        warnings.append(
            f"第 {_line_number(text, match.start())} 行含待补占位符：{match.group(0)}"
        )

    risk_count = 0
    for term in RISK_TERMS:
        start = 0
        while True:
            offset = text.find(term, start)
            if offset < 0:
                break
            risk_count += 1
            warnings.append(f"第 {_line_number(text, offset)} 行含需核验的强断言：{term}")
            start = offset + len(term)

    percent_matches = list(PERCENT_CHANGE.finditer(text))
    if percent_matches and not HAS_BASE.search(text):
        warnings.append("出现百分比变化表述；请核对基数、比较区间以及是否应写为百分点。")
    if "%" in text and "百分点" in text:
        warnings.append("同一文本同时出现 % 与百分点；请核对单位和计算口径。")

    # --- Layer 2: Human-Voice & AI-Slop Diagnostics ---
    ai_cliche_count = 0
    body = _strip_headings(text).strip()
    body_paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    expressive = profile in ("speech", "commentary", "narrative", "general")

    if expressive:
        for pattern, label in TIER1_AI_PATTERNS:
            for match in pattern.finditer(text):
                ai_cliche_count += 1
                warnings.append(
                    f"第 {_line_number(text, match.start())} 行命中高危 AI/套话模式（{label}）：{match.group(0)}"
                )

    overuse_limit = 2 if profile in ("speech", "commentary", "narrative") else 3
    for pattern, label in TIER2_OVERUSE_PATTERNS:
        matches = list(pattern.finditer(text))
        if len(matches) >= overuse_limit:
            ai_cliche_count += len(matches)
            warnings.append(
                f"全文高频出现 {len(matches)} 次{label}，建议降频或改写以增强活人感。"
            )

    inflation_matches = list(VERB_INFLATION.finditer(text))
    if inflation_matches:
        ai_cliche_count += len(inflation_matches)
        first_line = _line_number(text, inflation_matches[0].start())
        warnings.append(
            f"检测到 {len(inflation_matches)} 处虚动词+抽象名词结构（首次见第 {first_line} 行：{inflation_matches[0].group(0)}），建议还原为主语+具体动词。"
        )

    if expressive and body_paragraphs:
        first_para = body_paragraphs[0].lstrip("“\"‘' ")
        if OPENING_CLICHE.search(first_para):
            ai_cliche_count += 1
            warnings.append("开篇命中宏大背景起手式（近年来/随着……），建议改为具体切口、现场或真问题直入。")
        if len(body_paragraphs) >= 2 and CLOSING_CLICHE.search(body_paragraphs[-1]):
            ai_cliche_count += 1
            warnings.append("结尾命中套路总结或强行升华表达，建议改用画面定格、冷峻大实话或留白收束。")

    if profile in ("speech", "commentary", "narrative"):
        bold_bullets = [
            idx for idx, line in enumerate(text.splitlines(), 1)
            if BOLD_BULLET_LINE.match(line)
        ]
        if len(bold_bullets) >= 3:
            ai_cliche_count += len(bold_bullets)
            warnings.append(
                f"检测到 {len(bold_bullets)} 行“加粗小标题列表”（如第 {bold_bullets[0]} 行），"
                f"在 {profile} 文体中易显 AI 报告腔，建议转为连贯自然段。"
            )

    sentences = _extract_sentences(body)
    de_heavy_count = 0
    long_speech_count = 0
    for sent in sentences:
        clauses = [c.strip() for c in re.split(r"[，,：:]", sent) if c.strip()]
        if any(clause.count("的") >= 3 for clause in clauses):
            de_heavy_count += 1
        if profile == "speech" and len(sent) > 42 and "，" not in sent and "," not in sent:
            long_speech_count += 1
    if de_heavy_count:
        warnings.append(f"有 {de_heavy_count} 个句子存在单分句 3 个及以上“的”字叠罗汉，疑有翻译腔长定语，建议拆为汉语意合流水句。")
    if long_speech_count:
        warnings.append(f"演讲稿中有 {long_speech_count} 句超过 42 字且无逗号停顿，口头播讲易喘气，建议切短。")

    avg_sent_len = round(statistics.mean(len(s) for s in sentences), 1) if sentences else 0.0
    sent_stdev = round(statistics.pstdev(len(s) for s in sentences), 1) if len(sentences) >= 2 else 0.0
    if profile in ("speech", "commentary", "narrative") and len(sentences) >= 6 and sent_stdev < 4.5:
        warnings.append(
            f"句长分布偏均匀（共 {len(sentences)} 句，均值 {avg_sent_len} 字，标准差 {sent_stdev}），"
            "建议在转折或重点处穿插短断句以拉开节奏波形。"
        )

    stats: dict[str, int | float] = {
        "characters": char_count,
        "paragraphs": len(paragraphs),
        "headings": len(headings),
        "sentences": len(sentences),
        "avg_sent_len": avg_sent_len,
        "sent_stdev": sent_stdev,
        "placeholders": placeholder_count,
        "risk_terms": risk_count,
        "ai_cliches": ai_cliche_count,
    }
    return errors, sorted(set(warnings)), stats


def self_test() -> int:
    good = "# 摘要\n\n已核实的文本。"
    errors, warnings, stats = inspect_text(
        good, profile="formal", min_chars=1, required_headings=["摘要"], check_heading_order=True
    )
    assert not errors and not warnings and stats["headings"] == 1

    risky = "# 草稿\n\n[待核] 项目保证全面实现，能耗下降 2%，另下降 3 个百分点。"
    errors, warnings, stats = inspect_text(
        risky,
        profile="formal",
        required_headings=["草稿", "结论"],
        check_heading_order=True,
    )
    assert any("缺少必需标题" in item for item in errors)
    assert stats["placeholders"] == 1 and stats["risk_terms"] >= 2
    assert any("百分点" in item for item in warnings)

    order_errors, _, _ = inspect_text(
        "# 结论\n\n# 依据\n", required_headings=["依据", "结论"], check_heading_order=True
    )
    assert any("顺序" in item for item in order_errors)

    ai_slop = (
        "随着数字化转型的快速发展，企业进行了深入的探讨。\n\n"
        "- **核心要点：** 这不是技术问题，而是认知问题。\n"
        "- **关键抓手：** 这不是工具问题，而是生态赋能闭环。\n"
        "- **落地路径：** 值得注意的是，这种基于多维度协同的面向全链路的具有前瞻性的方案很难落地。\n\n"
        "综上所述，展望未来，这不仅是一次技术升级，更是一场深刻变革。"
    )
    errors, warnings, stats = inspect_text(ai_slop, profile="speech")
    assert not errors
    assert stats["ai_cliches"] >= 5
    assert any("宏大背景起手式" in item for item in warnings)
    assert any("加粗小标题列表" in item for item in warnings)
    assert any("“的”字叠罗汉" in item for item in warnings)
    assert any("套路总结" in item for item in warnings)

    human_speech = (
        "各位同行好。今天不聊趋势，聊聊我们最近四十天踩的一个坑。\n\n"
        "三个车间，四十八台老设备，装上传感器只花了两周。"
        "真让我睡不着觉的，是第三周的一张表：系统抓出了两台夜里空载白耗电的机器，一线班长的漏填率却飙到将近四成。\n\n"
        "卡点不在算法。系统逼着班长每次多填六个字段，机器正转着，谁有功夫做填空题？\n\n"
        "眼下我们只干一件事：先把六个字段砍掉四个。等车间顺手用了，再回来报真账。"
    )
    errors, warnings, stats = inspect_text(human_speech, profile="speech")
    assert not errors and not warnings, f"Unexpected warnings on clean human speech: {warnings}"
    assert stats["sent_stdev"] >= 4.5

    print("PASS: lint_draft self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="UTF-8 draft to inspect")
    parser.add_argument(
        "--profile",
        choices=PROFILES,
        default="general",
        help="writing domain profile for human-voice & style diagnostics",
    )
    parser.add_argument("--min-chars", type=int)
    parser.add_argument("--max-chars", type=int)
    parser.add_argument("--max-paragraph-chars", type=int)
    parser.add_argument("--require-heading", action="append", default=[])
    parser.add_argument("--check-heading-order", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return self_test()
    if args.file is None:
        parser.error("provide a draft file or --self-test")

    try:
        text = args.file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: cannot read draft: {exc}", file=sys.stderr)
        return 1

    errors, warnings, stats = inspect_text(
        text,
        profile=args.profile,
        min_chars=args.min_chars,
        max_chars=args.max_chars,
        max_paragraph_chars=args.max_paragraph_chars,
        required_headings=args.require_heading,
        check_heading_order=args.check_heading_order,
    )
    print(
        "INFO: "
        f"profile={args.profile} characters={stats['characters']} "
        f"paragraphs={stats['paragraphs']} headings={stats['headings']} "
        f"sentences={stats['sentences']} avg_sent_len={stats['avg_sent_len']} "
        f"sent_stdev={stats['sent_stdev']} ai_cliches={stats['ai_cliches']}"
    )
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print("FAIL: draft checks require attention" if errors else "PASS: deterministic checks complete")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
