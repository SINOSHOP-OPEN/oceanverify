# 独立审查角色 V1.0

| 角色 | 职责 |
|---|---|
| Model Author | 建立物理模型 |
| Developer | 编写与维护程序 |
| Test Engineer | 执行测试 |
| Independent Reviewer | 独立审查 |
| Release Manager | 批准公开版本 |

## 分离原则

早期可由同一人兼任多角色，但作者自测不得标记为独立审查。
`review.independent_review` 为真时，须有区别于作者的自测记录。
审查状态由程序记录，不接受人工改写。
