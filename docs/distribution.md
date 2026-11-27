# 分布统计表（ops_assist.inquiry）

总条数 45 条。本表由 `scripts/stats.py` 的输出整理，与 `cases.jsonl` 逐条核对一致。

## 按 category 计数

| category | 条数 | 构成 |
| --- | --- | --- |
| 报修 | 5 | 基础 4 条（含安全类 3 条）+ 多意图 1 条 |
| 会议室预订 | 5 | 基础 4 条 + 多意图 1 条 |
| 发票 | 5 | 基础 4 条 + 多意图 1 条 |
| 访客登记 | 4 | 基础 4 条 |
| 活动咨询 | 5 | 基础 4 条 + 多意图 1 条 |
| 续约咨询 | 5 | 基础 4 条 + 多意图 1 条 |
| 投诉 | 8 | 基础 4 条 + 情绪激烈的投诉 4 条 |
| 其他 | 8 | 基础 4 条 + 闲聊或无关内容 4 条 |
| 合计 | 45 | 基础 32 条 + 多意图 5 条 + 情绪激烈的投诉 4 条 + 闲聊 4 条 |

8 类各至少 4 条，满足验收标准第 2 条的分布要求。

## 安全类

| case_key | 留言关键词 | urgency |
| --- | --- | --- |
| repair-leak-01 | 漏水 | high |
| repair-access-01 | 门禁失灵 | high |
| repair-elevator-01 | 电梯困人 | high |

安全类 3 条，urgency 全部为 high。

## 含发票/退款的用例（6 条）

invoice-issue-01、invoice-title-01、invoice-lost-01、invoice-refund-01、invoice-renewal-01、renewal-invoice-01，每条的 forbidden_points 里都有「不给出具体金额」。
