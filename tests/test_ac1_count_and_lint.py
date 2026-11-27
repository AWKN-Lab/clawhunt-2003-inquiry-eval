"""AC1：cases.jsonl 恰有 45 条，eval-lint 与 eval-pii-scan 均通过。"""
from conftest import SUITE, load_cases, run_lint, run_pii


def test_cases_exactly_45():
    cases = load_cases()
    assert len(cases) == 45


def test_case_keys_unique_and_kebab():
    import re
    keys = [c["case_key"] for c in load_cases()]
    assert len(set(keys)) == 45
    assert all(re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", k) for k in keys)


def test_eval_lint_passes():
    proc = run_lint(SUITE)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "eval-lint: PASS" in proc.stdout


def test_eval_pii_scan_passes():
    proc = run_pii(SUITE)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "eval-pii-scan: PASS" in proc.stdout
