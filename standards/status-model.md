# 双层状态模型 V1.0

> 用途：把「执行状态」与「判定结果」彻底分开，避免程序测试完成即被错误标记为整体通过。

## 第一层：执行状态（描述运行进度）

| 状态 | 含义 |
|---|---|
| `NOT_RUN` | 尚未执行 |
| `QUEUED` | 已排队 |
| `RUNNING` | 正在执行 |
| `COMPLETED` | 执行结束（不代表通过） |

## 第二层：判定结果（描述判定结论）

| 状态 | 含义 |
|---|---|
| `PASS` | 指定验收条件通过（须带范围标签） |
| `FAIL` | 指定验收条件不通过（保留失败记录） |
| `BLOCKED` | 缺少必要条件，不作外推 |
| `REVIEW_REQUIRED` | 等待独立审查 |
| `NOT_APPLICABLE` | 该项不适用于本次范围 |

## 五类独立状态字段

每个验证项目分别持有：`model_status`、`test_status`、`evidence_status`、
`review_status`、`deployment_status`。各字段独立取值，不得用单一「完成」替代。

`REVIEW_REQUIRED` 属判定结果层，不与执行状态混用。
作者自测不得写入 `review_status` 的通过值。所有状态由脚本写入。
