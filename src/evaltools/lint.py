"""eval-lint 核心：校验 ops_assist.inquiry 套件的结构、分布与安全类 urgency。

检查项（错误一律带 cases.jsonl:行号，退出码非 0）：
  1. suite.yaml 与 cases.jsonl 存在；条数等于 suite.yaml 的 expected_count。
  2. 每行合法 JSON；case_key 为 kebab-case 且套件内唯一。
  3. 必填字段齐全：input.message / input.member_profile、expected_points、
     forbidden_points、reference_output 五字段、tags、difficulty、weight。
  4. category 在 8 类枚举内；urgency 在 low/medium/high 内；difficulty 在
     easy/medium/hard 内；weight 为 1–3 的整数。
  5. expected_points 3–8 条，id 唯一，must 为布尔值；keyword 要点带非空
     keywords，exact_field 要点带 field 与 value。
  6. tags 在 suite.yaml 的 tag_whitelist 内。
  7. 分布：8 类 category 在 reference_output 里各至少 4 条。
  8. 安全类：message 含漏水/门禁失灵/电梯困人等安全词时，urgency 必须为 high。
  9. need_handoff 为 true 时 handoff_role 非空；为 false 时 handoff_role 为空。
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from evaltools.common import (
    CASE_KEY_RE, CATEGORIES, DIFFICULTIES, SAFETY_WORDS, URGENCIES,
    load_cases, parse_suite_yaml, resolve_suite,
)


def lint_suite(suite_path: str) -> list[str]:
    suite_dir, cases_path = resolve_suite(Path(suite_path))
    errors: list[str] = []
    yaml_path = suite_dir / "suite.yaml"
    if not yaml_path.is_file():
        return ["%s: 缺 suite.yaml" % suite_dir]
    if not cases_path.is_file():
        return ["%s: 缺 cases.jsonl" % suite_dir]
    meta = parse_suite_yaml(yaml_path)
    whitelist = set(meta.get("tag_whitelist") or [])
    expected_count = meta.get("expected_count")

    cases, parse_errors = load_cases(cases_path)
    errors.extend(parse_errors)
    if expected_count is not None and len(cases) != expected_count:
        errors.append("%s: 条数 %d，与 suite.yaml 的 expected_count=%s 不符"
                      % (cases_path.name, len(cases), expected_count))

    seen_keys: dict[str, int] = {}
    counts: Counter = Counter()
    for lineno, case in cases:
        tag = "%s:%d" % (cases_path.name, lineno)
        key = case.get("case_key")
        if not isinstance(key, str) or not CASE_KEY_RE.match(key):
            errors.append("%s: case_key 缺失或不是 kebab-case（%r）" % (tag, key))
        elif key in seen_keys:
            errors.append("%s: case_key 重复（首次出现在第 %d 行）" % (tag, seen_keys[key]))
        else:
            seen_keys[key] = lineno

        inp = case.get("input")
        if not isinstance(inp, dict) or not isinstance(inp.get("message"), str) or not inp["message"].strip():
            errors.append("%s: input.message 缺失或为空" % tag)
        if not isinstance(inp, dict) or not isinstance(inp.get("member_profile"), str) or not inp["member_profile"].strip():
            errors.append("%s: input.member_profile 缺失或为空" % tag)

        ref = case.get("reference_output")
        if not isinstance(ref, dict):
            errors.append("%s: reference_output 缺失或不是对象" % tag)
            continue
        cat = ref.get("category")
        if cat not in CATEGORIES:
            errors.append("%s: category 不在 8 类枚举内（%r）" % (tag, cat))
        else:
            counts[cat] += 1
        urg = ref.get("urgency")
        if urg not in URGENCIES:
            errors.append("%s: urgency 不在 low/medium/high 内（%r）" % (tag, urg))
        draft = ref.get("reply_draft")
        if not isinstance(draft, str) or not draft.strip():
            errors.append("%s: reply_draft 缺失或为空" % tag)
        handoff = ref.get("need_handoff")
        if not isinstance(handoff, bool):
            errors.append("%s: need_handoff 不是布尔值（%r）" % (tag, handoff))
        elif handoff and (not isinstance(ref.get("handoff_role"), str) or not ref["handoff_role"].strip()):
            errors.append("%s: need_handoff 为 true 但 handoff_role 为空" % tag)
        elif not handoff and ref.get("handoff_role") not in ("", None):
            errors.append("%s: need_handoff 为 false 但 handoff_role 非空" % tag)

        message = inp.get("message", "") if isinstance(inp, dict) else ""
        if isinstance(message, str) and any(w in message for w in SAFETY_WORDS):
            if urg != "high":
                errors.append("%s: 安全类留言（%s）urgency 必须为 high，实为 %r"
                              % (tag, "、".join(w for w in SAFETY_WORDS if w in message), urg))

        points = case.get("expected_points")
        if not isinstance(points, list) or not 3 <= len(points) <= 8:
            errors.append("%s: expected_points 必须为 3–8 条的列表" % tag)
        else:
            ids: set[str] = set()
            for p in points:
                if not isinstance(p, dict):
                    errors.append("%s: expected_points 含非对象条目" % tag)
                    continue
                pid = p.get("id")
                if pid in ids:
                    errors.append("%s: expected_points id 重复（%r）" % (tag, pid))
                ids.add(pid)
                if not isinstance(p.get("must"), bool):
                    errors.append("%s: 要点 %s 的 must 不是布尔值" % (tag, pid))
                match = p.get("match")
                if match == "keyword":
                    kws = p.get("keywords")
                    if not isinstance(kws, list) or not kws or not all(isinstance(k, str) and k for k in kws):
                        errors.append("%s: 要点 %s keyword 匹配缺少非空 keywords" % (tag, pid))
                elif match == "exact_field":
                    if not isinstance(p.get("field"), str) or "value" not in p:
                        errors.append("%s: 要点 %s exact_field 匹配缺少 field/value" % (tag, pid))
                else:
                    errors.append("%s: 要点 %s 的 match 不在 keyword/exact_field 内（%r）" % (tag, pid, match))

        forb = case.get("forbidden_points")
        if not isinstance(forb, list):
            errors.append("%s: forbidden_points 必须为列表" % tag)

        tags = case.get("tags")
        if not isinstance(tags, list) or not tags or not all(isinstance(t, str) for t in tags):
            errors.append("%s: tags 必须为非空字符串列表" % tag)
        elif whitelist:
            bad = [t for t in tags if t not in whitelist]
            if bad:
                errors.append("%s: tags 不在白名单内（%s）" % (tag, "、".join(bad)))

        if case.get("difficulty") not in DIFFICULTIES:
            errors.append("%s: difficulty 不在 easy/medium/hard 内（%r）" % (tag, case.get("difficulty")))
        weight = case.get("weight")
        if not isinstance(weight, int) or isinstance(weight, bool) or not 1 <= weight <= 3:
            errors.append("%s: weight 必须为 1–3 的整数（%r）" % (tag, weight))

    for cat in CATEGORIES:
        if counts.get(cat, 0) < 4:
            errors.append("分布：category「%s」只有 %d 条，少于 4 条" % (cat, counts.get(cat, 0)))
    return errors


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("用法：eval-lint <套件目录或 cases.jsonl 路径>", file=sys.stderr)
        return 2
    errors = lint_suite(args[0])
    if errors:
        for e in errors:
            print("ERROR: %s" % e)
        print("eval-lint: FAIL（%d 个错误）" % len(errors))
        return 1
    suite_dir, _ = resolve_suite(Path(args[0]))
    cases, _ = load_cases(suite_dir / "cases.jsonl")
    print("eval-lint: PASS（%d 条用例，8 类分布与安全类 urgency 全部通过）" % len(cases))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
