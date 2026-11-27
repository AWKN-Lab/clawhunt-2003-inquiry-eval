"""eval-run 核心：用 echo mock 跑通评测并生成报告。

mock 方式：被测工具的输出直接取每条用例的 reference_output（echo），
不调任何真实模型与真实接口；评分只做机器可判的两类要点：
  - exact_field：mock 输出的字段值与要点 value 相等；
  - keyword：要点 keywords 全出现在 mock 的 reply_draft 里。
用例通过条件：全部 must 要点通过。通过率达到 suite.yaml 的
pass_threshold 即整套通过，退出码 0；否则非 0。
报告写到 --out 目录（默认 reports/）：eval-report.json 与 eval-report.md。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from evaltools.common import load_cases, parse_suite_yaml, resolve_suite


def score_point(point: dict, mock: dict) -> bool:
    match = point.get("match")
    if match == "exact_field":
        return mock.get(point.get("field")) == point.get("value")
    if match == "keyword":
        draft = mock.get("reply_draft", "")
        kws = point.get("keywords") or []
        return isinstance(draft, str) and all(k in draft for k in kws)
    return False


def run_suite(suite_path: str, out_dir: Path) -> tuple[dict, int]:
    suite_dir, cases_path = resolve_suite(Path(suite_path))
    meta = parse_suite_yaml(suite_dir / "suite.yaml")
    threshold = float(meta.get("pass_threshold", 0.8))
    cases, errors = load_cases(cases_path)
    if errors:
        raise RuntimeError("cases.jsonl 解析失败：%s" % "; ".join(errors))
    results = []
    for _, case in cases:
        mock = dict(case.get("reference_output") or {})  # echo mock：原样回显标准答案
        failed = [p.get("id") for p in case.get("expected_points") or []
                  if p.get("must") and not score_point(p, mock)]
        results.append({"case_key": case.get("case_key"), "passed": not failed,
                        "failed_points": failed})
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    rate = passed / total if total else 0.0
    report = {
        "suite_key": meta.get("suite_key"),
        "version": meta.get("version"),
        "mock": "echo (reference_output)",
        "total": total,
        "passed": passed,
        "pass_rate": round(rate, 4),
        "pass_threshold": threshold,
        "overall_pass": rate >= threshold,
        "cases": results,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "eval-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = ["# eval-run 报告（echo mock）", "",
          "- 套件：%s（版本 %s）" % (report["suite_key"], report["version"]),
          "- mock：echo（被测输出取 reference_output 原样回显）",
          "- 用例：%d 条，通过 %d 条，通过率 %.2f，阈值 %.2f，结论：%s"
          % (total, passed, rate, threshold, "通过" if report["overall_pass"] else "不通过"),
          "", "## 逐条结果", ""]
    for r in results:
        md.append("- %s：%s%s" % (r["case_key"], "通过" if r["passed"] else "不通过",
                                 "" if r["passed"] else "（未通过要点：%s）" % "、".join(r["failed_points"])))
    (out_dir / "eval-report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report, (0 if report["overall_pass"] else 1)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="eval-run")
    ap.add_argument("suite", help="套件目录或 cases.jsonl 路径")
    ap.add_argument("--out", default="reports", help="报告输出目录（默认 reports/）")
    args = ap.parse_args(argv)
    try:
        report, code = run_suite(args.suite, Path(args.out))
    except RuntimeError as exc:
        print("eval-run: FAIL（%s）" % exc, file=sys.stderr)
        return 1
    print("eval-run: %d/%d 通过，通过率 %.2f（阈值 %.2f），报告见 %s/eval-report.md"
          % (report["passed"], report["total"], report["pass_rate"],
             report["pass_threshold"], args.out))
    print("eval-run: %s" % ("PASS" if code == 0 else "FAIL"))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
