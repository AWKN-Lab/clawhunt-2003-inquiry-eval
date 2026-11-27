"""AC2：8 类 category 各至少 4 条，安全类留言全部标注 urgency=high。"""
from collections import Counter

from conftest import SUITE, load_cases, run_stats

EXPECTED_COUNTS = {"报修": 5, "会议室预订": 5, "发票": 5, "访客登记": 4,
                   "活动咨询": 5, "续约咨询": 5, "投诉": 8, "其他": 8}
SAFETY_WORDS = ("漏水", "门禁失灵", "电梯困人", "停电", "燃气", "火警", "漏电", "被困")


def test_each_category_at_least_4():
    counts = Counter(c["reference_output"]["category"] for c in load_cases())
    assert dict(counts) == EXPECTED_COUNTS
    assert all(v >= 4 for v in counts.values())


def test_safety_all_high():
    safety = [c for c in load_cases()
              if any(w in c["input"]["message"] for w in SAFETY_WORDS)]
    assert len(safety) == 3
    assert all(c["reference_output"]["urgency"] == "high" for c in safety)
    assert {c["case_key"] for c in safety} == {
        "repair-leak-01", "repair-access-01", "repair-elevator-01"}


def test_stats_script_passes():
    proc = run_stats(SUITE)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "stats: PASS" in proc.stdout
    for cat, n in EXPECTED_COUNTS.items():
        assert "%s：%d 条" % (cat, n) in proc.stdout
