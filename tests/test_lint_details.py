"""lint 细节：非法夹具必须被报出行号，合法套件必须通过。"""
import pytest

from conftest import FIXTURES, SUITE, run_lint, run_pii

INVALID = [
    ("invalid-duplicate-key", "case_key 重复"),
    ("invalid-bad-category", "category 不在 8 类枚举内"),
    ("invalid-few-points", "expected_points 必须为 3–8 条"),
    ("invalid-bad-json", "JSON 非法"),
    ("invalid-safety-not-high", "urgency 必须为 high"),
]


@pytest.mark.parametrize("name,fragment", INVALID)
def test_invalid_fixture_rejected(name, fragment):
    proc = run_lint(FIXTURES / name)
    assert proc.returncode != 0
    assert fragment in proc.stdout + proc.stderr


def test_missing_forbidden_amount_fixture_structurally_clean_but_fails_pii():
    # 该夹具是单条用例的局部套件：lint 的分布检查（8 类各至少 4 条）会报，
    # 但不应有任何结构错误；缺的发票禁令应由 pii-scan 拦下。
    fixture = FIXTURES / "invalid-missing-forbidden-amount"
    lint_proc = run_lint(fixture)
    structural = [line for line in lint_proc.stdout.splitlines()
                  if line.startswith("ERROR:") and "分布：" not in line]
    assert structural == [], lint_proc.stdout
    proc = run_pii(fixture)
    assert proc.returncode != 0


def test_suite_yaml_fields():
    from evaltools.common import parse_suite_yaml
    meta = parse_suite_yaml(SUITE / "suite.yaml")
    assert meta["suite_key"] == "ops_assist.inquiry"
    assert meta["expected_count"] == 45
    assert float(meta["pass_threshold"]) == 0.8
    assert "repair" in meta["tag_whitelist"] and "safety" in meta["tag_whitelist"]
