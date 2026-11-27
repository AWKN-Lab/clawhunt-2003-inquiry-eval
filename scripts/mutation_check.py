#!/usr/bin/env python3
"""变异自证：证明分布统计与 PII 扫描真能抓住回归。

- A 相：原样全量 pytest，全过。
- B1 相：复制一份仓，把第一条安全类用例的 urgency 由 high 改成 medium，
  跑 scripts/stats.py，该脚本必须退出非 0（安全类 urgency 检查真在工作）。
- B2 相：复制一份仓，删掉一条发票用例 forbidden_points 里的「不给出具体金额」，
  跑 scripts/eval-pii-scan，该脚本必须退出非 0（发票禁令检查真在工作）。
- C 相：原样全量 pytest 再跑一遍，全过；并核对 cases.jsonl SHA256 变异
  前后一致（变异只动临时副本，不动本仓任何文件）。

变异实验只在临时目录里做，不改本仓任何文件。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals" / "suites" / "ops_assist.inquiry" / "cases.jsonl"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pick_py() -> str:
    for cand in (ROOT / ".venv" / "bin" / "python", Path(sys.executable)):
        try:
            proc = subprocess.run([str(cand), "-c", "import pytest"],
                                  capture_output=True, timeout=30)
            if proc.returncode == 0:
                return str(cand)
        except (OSError, subprocess.SubprocessError):
            continue
    return sys.executable


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def main() -> int:
    py = pick_py()
    before = sha256(CASES)
    print("cases.jsonl sha256 before: %s" % before)

    print("=== PHASE A: 原样全量 pytest ===")
    code_a, out_a = run([py, "-m", "pytest", "-q"], ROOT)
    print(out_a, end="")
    print("PHASE A exit=%d" % code_a)
    if code_a != 0:
        print("MUTATION CHECK: FAIL（A 相原样测试未全过）")
        return 1

    print("=== PHASE B1: 变异（安全类 urgency high 改 medium）跑 stats ===")
    code_b1, out_b1 = -1, ""
    with tempfile.TemporaryDirectory(prefix="2003-mutation-b1-") as tmp:
        copy = Path(tmp) / "repo"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(
            ".venv", "__pycache__", ".pytest_cache", "evidence", "reports", ".tmp-pip"))
        target = copy / "evals" / "suites" / "ops_assist.inquiry" / "cases.jsonl"
        lines = target.read_text(encoding="utf-8").splitlines()
        mutated = False
        for i, raw in enumerate(lines):
            obj = json.loads(raw)
            if obj["case_key"] == "repair-leak-01":
                obj["reference_output"]["urgency"] = "medium"
                obj["expected_points"][1]["value"] = "medium"
                lines[i] = json.dumps(obj, ensure_ascii=False)
                mutated = True
                break
        assert mutated, "B1 变异锚点用例未找到"
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        code_b1, out_b1 = run([sys.executable, "scripts/stats.py",
                               "evals/suites/ops_assist.inquiry"], copy)
        print(out_b1, end="")
        print("PHASE B1 exit=%d" % code_b1)
    if code_b1 == 0:
        print("MUTATION CHECK: FAIL（B1 相变异后 stats 仍通过，安全类检查抓不住回归）")
        return 1
    if "urgency" not in out_b1 and "high" not in out_b1:
        print("MUTATION CHECK: FAIL（B1 相变红原因不是安全类 urgency）")
        return 1

    print("=== PHASE B2: 变异（删发票用例的「不给出具体金额」禁令）跑 eval-pii-scan ===")
    code_b2, out_b2 = -1, ""
    with tempfile.TemporaryDirectory(prefix="2003-mutation-b2-") as tmp:
        copy = Path(tmp) / "repo"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(
            ".venv", "__pycache__", ".pytest_cache", "evidence", "reports", ".tmp-pip"))
        target = copy / "evals" / "suites" / "ops_assist.inquiry" / "cases.jsonl"
        lines = target.read_text(encoding="utf-8").splitlines()
        mutated = False
        for i, raw in enumerate(lines):
            obj = json.loads(raw)
            if obj["case_key"] == "invoice-issue-01":
                obj["forbidden_points"] = [p for p in obj["forbidden_points"]
                                           if p != "不给出具体金额"]
                lines[i] = json.dumps(obj, ensure_ascii=False)
                mutated = True
                break
        assert mutated, "B2 变异锚点用例未找到"
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        code_b2, out_b2 = run([sys.executable, "scripts/eval-pii-scan",
                               "evals/suites/ops_assist.inquiry"], copy)
        print(out_b2, end="")
        print("PHASE B2 exit=%d" % code_b2)
    if code_b2 == 0:
        print("MUTATION CHECK: FAIL（B2 相变异后 eval-pii-scan 仍通过，发票禁令检查抓不住回归）")
        return 1
    if "不给出具体金额" not in out_b2:
        print("MUTATION CHECK: FAIL（B2 相变红原因不是发票禁令缺失）")
        return 1

    print("=== PHASE C: 原样全量 pytest + cases.jsonl 哈希核对 ===")
    code_c, out_c = run([py, "-m", "pytest", "-q"], ROOT)
    print(out_c, end="")
    print("PHASE C exit=%d" % code_c)
    after = sha256(CASES)
    print("cases.jsonl sha256 after: %s" % after)
    if code_c != 0 or after != before:
        print("MUTATION CHECK: FAIL（C 相未全过或 cases.jsonl 被改动）")
        return 1

    print("MUTATION CHECK: PASS（A 相全过；B1 相安全类变异后 stats 变红且原因正确；"
          "B2 相发票禁令变异后 eval-pii-scan 变红且原因正确；C 相全过，cases.jsonl 未变）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
