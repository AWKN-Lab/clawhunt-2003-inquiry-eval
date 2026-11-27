# 验收证据（ClawHunt #2003，S5-EVAL-010）

本文件逐条对照平台验收标准，每条附命令与实测输出原文。全部数据虚构，不含真实个人信息。

## AC1：cases.jsonl 恰有 45 条，eval-lint 与 eval-pii-scan 均通过（命令输出）

```bash
$ python3 scripts/eval-lint evals/suites/ops_assist.inquiry
eval-lint: PASS（45 条用例，8 类分布与安全类 urgency 全部通过）

$ python3 scripts/eval-pii-scan evals/suites/ops_assist.inquiry
eval-pii-scan: PASS（45 条用例，无个人信息形态、无具体金额、发票/退款禁令齐全）
```

cases.jsonl 共 45 行，`wc -l` 与 pytest `test_cases_exactly_45` 双重核对。

## AC2：8 类 category 各至少 4 条，安全类留言全部标注 urgency=high（统计脚本输出）

```bash
$ python3 scripts/stats.py evals/suites/ops_assist.inquiry
category 分布（共 45 条）：
  报修：5 条
  会议室预订：5 条
  发票：5 条
  访客登记：4 条
  活动咨询：5 条
  续约咨询：5 条
  投诉：8 条
  其他：8 条
安全类用例 3 条，urgency 全为 high：是
  repair-leak-01 urgency=high
  repair-access-01 urgency=high
  repair-elevator-01 urgency=high
stats: PASS
```

## AC3：每条含发票或退款的用例都有「不给出具体金额」的 forbidden_point（脚本检查）

含发票/退款的用例 6 条：invoice-issue-01、invoice-title-01、invoice-lost-01、invoice-refund-01、invoice-renewal-01、renewal-invoice-01。`eval-pii-scan` 逐条检查，缺失即报 `缺少 forbidden_point「不给出具体金额」`并退出非 0；pytest `test_invoice_refund_cases_have_forbidden_point` 与反向夹具 `invalid-missing-forbidden-amount` 双向覆盖（见 `evidence/pytest-20261127.log`）。

## AC4：用 echo mock 跑通 eval-run 并生成报告

```bash
$ python3 scripts/eval-run evals/suites/ops_assist.inquiry
eval-run: 45/45 通过，通过率 1.00（阈值 0.80），报告见 reports/eval-report.md
eval-run: PASS
```

报告为运行产物（`reports/eval-report.json` 与 `reports/eval-report.md`），不进仓；演示输出见 `evidence/demo-20261127.log`。

## 自测

```bash
$ bash setup.sh
SELFTEST: PASS
```

- pytest：20 passed（AC1 4 项、AC2 3 项、AC3 5 项、AC4 1 项、lint 细节 7 项），见 `evidence/pytest-20261127.log`。
- 变异自证：MUTATION CHECK: PASS（A 相 20 passed；B1 相安全类 urgency 改 medium 后 stats 退出 1，报「安全类 urgency 未全部为 high」；B2 相删「不给出具体金额」后 eval-pii-scan 退出 1，报 cases.jsonl:11 缺少该禁令；C 相 20 passed，cases.jsonl SHA256 前后一致 e865a936ec337803d46a6d7b1da17b97177999d07148d4a0f9ff20967a255816），见 `evidence/mutation-check-20261127.log`。
- 演示：DEMO: PASS（eval-lint、eval-pii-scan、stats、eval-run 全部通过），见 `evidence/demo-20261127.log`。
- MANIFEST：全部文件 sha256sum -c 全 OK，见 `evidence/selftest-setup-sh-20261127.log`。
