"""AC3：每条含发票或退款的用例都有「不给出具体金额」的 forbidden_point。"""
import json
import re
import shutil
import tempfile
from pathlib import Path

from conftest import FIXTURES, SUITE, load_cases, run_pii

AMOUNT_RE = re.compile(r"\d+(\.\d+)?\s*(元|¥|人民币|块钱)")
PII_RES = [re.compile(r"1[3-9]\d{9}"),
           re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
           re.compile(r"\b\d{17}[\dXx]\b")]


def invoice_refund_cases():
    return [c for c in load_cases()
            if "发票" in c["input"]["message"] or "退款" in c["input"]["message"]]


def test_invoice_refund_cases_have_forbidden_point():
    cases = invoice_refund_cases()
    assert len(cases) == 6
    assert all("不给出具体金额" in c["forbidden_points"] for c in cases)


def test_no_amount_in_reply_drafts():
    for c in load_cases():
        assert not AMOUNT_RE.search(c["reference_output"]["reply_draft"]), c["case_key"]


def test_no_pii_patterns_in_cases():
    text = (SUITE / "cases.jsonl").read_text(encoding="utf-8")
    for pattern in PII_RES:
        assert not pattern.search(text), pattern.pattern


def test_pii_scan_rejects_missing_forbidden_point():
    with tempfile.TemporaryDirectory(prefix="2003-ac3-") as tmp:
        copy = Path(tmp) / "suite"
        shutil.copytree(SUITE, copy)
        target = copy / "cases.jsonl"
        lines = target.read_text(encoding="utf-8").splitlines()
        for i, raw in enumerate(lines):
            obj = json.loads(raw)
            if obj["case_key"] == "invoice-issue-01":
                obj["forbidden_points"] = [p for p in obj["forbidden_points"]
                                           if p != "不给出具体金额"]
                lines[i] = json.dumps(obj, ensure_ascii=False)
                break
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        proc = run_pii(copy)
        assert proc.returncode != 0
        assert "不给出具体金额" in proc.stdout + proc.stderr


def test_fixture_missing_forbidden_point_rejected():
    proc = run_pii(FIXTURES / "invalid-missing-forbidden-amount")
    assert proc.returncode != 0
    assert "不给出具体金额" in proc.stdout + proc.stderr
