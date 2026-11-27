# clawhunt-2003-inquiry-eval

ClawHunt #2003（S5-EVAL-010）最小可验证样品：为「运营辅助」处理会员问询的能力编写评测集 `ops_assist.inquiry`，共 45 条。

## 套件

- `evals/suites/ops_assist.inquiry/suite.yaml`：套件元数据（suite_key、version、pass_threshold 0.8、expected_count 45、tag 白名单）。
- `evals/suites/ops_assist.inquiry/cases.jsonl`：45 条用例，每条含 input（会员留言原文 + 虚构会员档案）、expected_points（3–8 条，exact_field / keyword 两类机器可判要点）、forbidden_points、reference_output（{category, urgency, reply_draft, need_handoff, handoff_role}）。
- `schema/case.schema.json`：单条用例的 JSON Schema（与 `eval-lint` 实现同一份规则）。
- `docs/intent-guide.md`：8 类意图的判定说明、urgency 与转交规则、回复草稿要点。
- `docs/distribution.md`：分布统计表。

## 分布（45 条）

8 类各 4 条共 32 条；一条留言含多个意图 5 条；情绪激烈的投诉 4 条；闲聊或无关内容 4 条。最终计数：报修 5、会议室预订 5、发票 5、访客登记 4、活动咨询 5、续约咨询 5、投诉 8、其他 8。安全类 3 条（漏水、门禁失灵、电梯困人）全部 urgency=high。含发票/退款的用例 6 条，每条的 forbidden_points 里都有「不给出具体金额」。

## 命令

```bash
python3 scripts/eval-lint evals/suites/ops_assist.inquiry       # 结构、分布、安全类 urgency 校验
python3 scripts/eval-pii-scan evals/suites/ops_assist.inquiry   # 个人信息形态、具体金额、发票禁令检查
python3 scripts/stats.py evals/suites/ops_assist.inquiry        # 分布统计输出
python3 scripts/eval-run evals/suites/ops_assist.inquiry        # echo mock 跑通并生成 reports/eval-report.md
python3 scripts/demo.py                                          # 依次跑上面四步
```

`eval-run` 的 mock 是 echo：被测输出直接取每条用例的 reference_output 原样回显，不调任何真实模型与真实接口；评分只做 exact_field 与 keyword 两类机器可判要点。

## 一键复跑

```bash
bash setup.sh
```

自测依次跑 pytest、变异自证、演示、MANIFEST 核验，全部通过打印 `SELFTEST: PASS`。需要 Python >= 3.11；本机没有 pytest 时自动建 `.venv` 并安装 `requirements.txt`（只有 pytest）。

## 数据与保密

只用虚构的测试数据：会员企业以字母编号、联系人只写姓氏加「（虚构）」，不含任何真实个人信息、企业信息、手机号、邮箱与具体金额；交付物中不出现客户名称。被测工具输出在业务中只进复核队列、不得直接对外发送，AI 不计算金额。

## 对接点

- 本单无依赖；`eval-run` 是 echo mock，接真实被测工具时把 `src/evaltools/runner.py` 里取 reference_output 的那一行换成真实调用，其余评分逻辑不变。
- suite.yaml 的 `pass_threshold` 为 0.8；eval-run 通过率达到阈值即整套通过。
