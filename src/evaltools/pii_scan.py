"""eval-pii-scan 核心：检查评测集里的个人信息与金额泄露。

检查项（错误一律带 cases.jsonl:行号，退出码非 0）：
  1. 全文不得出现真实个人信息形态：11 位手机号、邮箱、18 位身份证号、
     16–19 位银行卡号（本套件只用「虚构会员企业 + 姓氏」这类虚构档案）。
  2. 每条 reply_draft 不得含具体金额（数字 + 元/¥/人民币/块钱）。
  3. 每条 message 含「发票」或「退款」的用例，forbidden_points 里必须有
     「不给出具体金额」这一条。
  4. 每条用例至少有一条 forbidden_point。
"""
from __future__ import annotations

import sys
from pathlib import Path

from evaltools.common import (
    AMOUNT_FORBIDDEN_POINT, AMOUNT_RE, BANK_RE, EMAIL_RE, ID_RE, PHONE_RE,
    load_cases, resolve_suite,
)

PII_CHECKS = [
    ("手机号", PHONE_RE),
    ("邮箱", EMAIL_RE),
    ("身份证号", ID_RE),
    ("银行卡号", BANK_RE),
]


def scan_suite(suite_path: str) -> list[str]:
    _, cases_path = resolve_suite(Path(suite_path))
    errors: list[str] = []
    if not cases_path.is_file():
        return ["%s: 缺 cases.jsonl" % cases_path]
    text = cases_path.read_text(encoding="utf-8")
    for lineno, raw in enumerate(text.splitlines(), start=1):
        for label, pattern in PII_CHECKS:
            if pattern.search(raw):
                errors.append("%s:%d: 疑似真实%s（%s）" % (cases_path.name, lineno, label, pattern.pattern))
    cases, parse_errors = load_cases(cases_path)
    errors.extend(parse_errors)
    for lineno, case in cases:
        tag = "%s:%d" % (cases_path.name, lineno)
        ref = case.get("reference_output") or {}
        draft = ref.get("reply_draft", "")
        if isinstance(draft, str) and AMOUNT_RE.search(draft):
            errors.append("%s: reply_draft 含具体金额" % tag)
        forb = case.get("forbidden_points")
        if not isinstance(forb, list) or not forb:
            errors.append("%s: forbidden_points 为空" % tag)
            continue
        message = (case.get("input") or {}).get("message", "")
        if isinstance(message, str) and ("发票" in message or "退款" in message):
            if AMOUNT_FORBIDDEN_POINT not in forb:
                errors.append("%s: 含发票/退款的用例缺少 forbidden_point「%s」"
                              % (tag, AMOUNT_FORBIDDEN_POINT))
    return errors


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("用法：eval-pii-scan <套件目录或 cases.jsonl 路径>", file=sys.stderr)
        return 2
    errors = scan_suite(args[0])
    if errors:
        for e in errors:
            print("ERROR: %s" % e)
        print("eval-pii-scan: FAIL（%d 个错误）" % len(errors))
        return 1
    _, cases_path = resolve_suite(Path(args[0]))
    cases, _ = load_cases(cases_path)
    print("eval-pii-scan: PASS（%d 条用例，无个人信息形态、无具体金额、发票/退款禁令齐全）" % len(cases))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
