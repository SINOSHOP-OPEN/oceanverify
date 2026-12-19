# 验证状态定义 V1.0

| 状态 | 定义 |
|---|---|
| NOT_RUN | 尚未执行 |
| RUNNING | 正在计算 |
| PASS | 指定验收条件通过 |
| FAIL | 指定验收条件不通过 |
| BLOCKED | 缺少必要条件 |
| REVIEW_REQUIRED | 等待独立审查 |

## PASS 范围标签

PASS 必须带范围，禁止无范围的绿色 PASS：

- `CODE_TEST_PASS`
- `MASS_CONSERVATION_PASS`
- `NUMERICAL_CONVERGENCE_PASS`
- `PHYSICAL_VALIDATION_PASS`
- `ENGINEERING_REVIEW_PASS`

状态由脚本输出，不接受人工改写。
