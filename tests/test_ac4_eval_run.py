"""AC4：用 echo mock 跑通 eval-run 并生成报告。"""
import json
import tempfile
from pathlib import Path

from conftest import SUITE, run_eval


def test_eval_run_passes_and_report():
    with tempfile.TemporaryDirectory(prefix="2003-ac4-") as tmp:
        out = Path(tmp) / "reports"
        proc = run_eval(SUITE, out)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "eval-run: PASS" in proc.stdout
        report = json.loads((out / "eval-report.json").read_text(encoding="utf-8"))
        assert report["total"] == 45
        assert report["passed"] == 45
        assert report["pass_rate"] == 1.0
        assert report["mock"] == "echo (reference_output)"
        assert report["overall_pass"] is True
        md = (out / "eval-report.md").read_text(encoding="utf-8")
        assert "45 条，通过 45 条" in md
        assert "repair-leak-01：通过" in md
