"""pytest 配置：仓根与 src 进 sys.path；运行各命令的助手。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

SUITE = ROOT / "evals" / "suites" / "ops_assist.inquiry"
FIXTURES = ROOT / "fixtures"


def run_cmd(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, cwd=str(cwd or ROOT))


def run_lint(path: Path) -> subprocess.CompletedProcess:
    return run_cmd([sys.executable, str(ROOT / "scripts" / "eval-lint"), str(path)])


def run_pii(path: Path) -> subprocess.CompletedProcess:
    return run_cmd([sys.executable, str(ROOT / "scripts" / "eval-pii-scan"), str(path)])


def run_stats(path: Path) -> subprocess.CompletedProcess:
    return run_cmd([sys.executable, str(ROOT / "scripts" / "stats.py"), str(path)])


def run_eval(suite: Path, out: Path) -> subprocess.CompletedProcess:
    return run_cmd([sys.executable, str(ROOT / "scripts" / "eval-run"), str(suite),
                    "--out", str(out)])


def load_cases() -> list[dict]:
    return [json.loads(line) for line in
            (SUITE / "cases.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
