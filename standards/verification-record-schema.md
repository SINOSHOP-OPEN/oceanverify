# 验证记录格式标准 V1.0

> 用途：统一各工程仓库的验证记录字段，使公开页面可从结构化数据生成，避免人工填报。

## verification.json 字段

| 字段 | 含义 | 公开层要求 |
|---|---|---|
| schema_version | 格式版本 | 必填 |
| project_id | 项目代号 | 必填 |
| verification_id | 验证项编号 | 必填 |
| title | 验证项名称 | 必填 |
| model_version | 模型版本标识 | 必填（不含实现参数） |
| verification_scope | 验证范围列表 | 必填（类别名，不含受控数值） |
| status | 验证状态 | 必填（见状态定义） |
| evidence.source_commit | 源码提交标识 | 公开提交 |
| evidence.parameter_hash | 参数版本哈希 | 仅哈希，不含参数值 |
| evidence.input_hash | 输入数据哈希 | 仅哈希 |
| evidence.result_hash | 结果文件哈希 | 仅哈希 |
| evidence.test_log | 测试记录入口 | 公开入口 |
| review.independent_review | 是否独立审查 | 布尔 |
| review.review_status | 审查状态 | 见状态定义 |

## 五状态（不得用单一「完成」替代）

- `model_status`：模型构建状态
- `test_status`：测试执行状态
- `evidence_status`：证据完整性状态
- `review_status`：独立审查状态
- `deployment_status`：公开部署状态

## 默认状态

新登记记录的默认状态为 `NOT_RUN`，表示尚未执行，不代表对已完成工作的判断。

## 禁止项

实现层参数值、配比、控制律、标定值、内部流转状态不进入本文件；
哈希字段只存摘要，不存原文。
