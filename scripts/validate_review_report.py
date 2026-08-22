"""Validate the user-facing review contract without reading chat history."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


REQUIRED_SECTIONS = ("## 一句话结论", "## 本期最值得关注", "## 准备写入 Todo", "## 技术附录")
REQUIRED_FINDING_FIELDS = ("发生了什么", "为什么重要", "证据", "当前状态", "建议", "不处理的影响", "Todo 去向")
JARGON = ("deterministic", "exact-session", "runtime incident", "unmanaged", "heuristic")


def validate_report(text: str) -> list[str]:
    errors: list[str] = []
    for section in REQUIRED_SECTIONS:
        if section not in text:
            errors.append(f"missing section: {section}")
    finding_matches = list(re.finditer(r"^### R-\d{2} — .+$", text, re.MULTILINE))
    if not finding_matches:
        errors.append("no R-XX finding found")
    if len(finding_matches) > 5:
        errors.append("more than five actionable findings")
    for index, match in enumerate(finding_matches):
        end = finding_matches[index + 1].start() if index + 1 < len(finding_matches) else text.find("\n## ", match.end())
        block = text[match.start():] if end == -1 else text[match.start():end]
        for field in REQUIRED_FINDING_FIELDS:
            if not re.search(rf"^- {re.escape(field)}：", block, re.MULTILINE):
                errors.append(f"{match.group(0)} missing field: {field}")
    appendix = text.find("## 技术附录")
    main_text = text if appendix == -1 else text[:appendix]
    for term in JARGON:
        if term.lower() in main_text.lower():
            errors.append(f"unexplained jargon before technical appendix: {term}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an AI workspace review report")
    parser.add_argument("report")
    args = parser.parse_args()
    path = Path(args.report)
    errors = validate_report(path.read_text(encoding="utf-8"))
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Review report contract passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
