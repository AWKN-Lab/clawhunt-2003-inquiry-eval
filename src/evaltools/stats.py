"""分布统计脚本核心：输出 8 类 category 的计数与安全类 urgency 核对。

通过条件：8 类各至少 4 条；message 含安全词的用例 urgency 全部为 high。
退出码 0 为通过，非 0 为不通过。
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from evaltools.common import CATEGORIES, SAFETY_WORDS, load_cases, resolve_suite


def stats_suite(suite_path: str) -> tuple[list[str], Counter, list[tuple[str, str]]]:
    """返回（输出行，分类计数，安全类[(case_key, urgency)]）。"""
    _, cases_path = resolve_suite(Path(suite_path))
    lines: list[str] = []
    counts: Counter = Counter()
    safety: list[tuple[str, str]] = []
    cases, errors = load_cases(cases_path)
    if errors:
        return errors, counts, safety
    for _, case in cases:
        ref = case.get("reference_output") or {}
        cat = ref.get("category")
        if cat in CATEGORIES:
            counts[cat] += 1
        message = (case.get("input") or {}).get("message", "")
        if isinstance(message, str) and any(w in message for w in SAFETY_WORDS):
            safety.append((case.get("case_key", "?"), ref.get("urgency", "?")))
    lines.append("category 分布（共 %d 条）：" % len(cases))
    for cat in CATEGORIES:
        lines.append("  %s：%d 条" % (cat, counts.get(cat, 0)))
    lines.append("安全类用例 %d 条，urgency 全为 high：%s"
                 % (len(safety), "是" if safety and all(u == "high" for _, u in safety) else "否"))
    for key, urg in safety:
        lines.append("  %s urgency=%s" % (key, urg))
    return lines, counts, safety


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("用法：stats <套件目录或 cases.jsonl 路径>", file=sys.stderr)
        return 2
    lines, counts, safety = stats_suite(args[0])
    for line in lines:
        print(line)
    bad = [c for c in CATEGORIES if counts.get(c, 0) < 4]
    if bad:
        print("stats: FAIL（以下分类少于 4 条：%s）" % "、".join(bad))
        return 1
    if not safety or any(u != "high" for _, u in safety):
        print("stats: FAIL（安全类 urgency 未全部为 high）")
        return 1
    print("stats: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
