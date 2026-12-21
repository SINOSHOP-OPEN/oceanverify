# OceanVerify V2.8 · 工程可信验证中心

> ② 工程可信验证层 · SINOSHOP 开放生态 · V2.8

## 定位

SINOSHOP 所有工程项目的统一公开验证入口：公开方法、独立复算、工程证据、版本追溯。
承接 BEIDOU7、SinoSFT、SinoTide、SinoPORT 的公开验证案例。

- GitHub Pages：`https://sinoshop-open.github.io/oceanverify/`
- 路由入口：`https://sinoshop.org/oceanverify/`

## 公开边界（强制）

- 只公开方法层与可复算判定逻辑；实现层参数、配比、控制律、标定值不对外披露。
- 项目状态只标注「公开可核验」事实，不发布开发进度或流转状态。
- PASS 由脚本判定并带范围标签，不手写、不伪造。
- 性能结论须带边界条件；超出边界标记 BLOCKED，不作外推。
- 不发放工程安全证书，不对物理安全作担保。

## 目录结构

```
oceanverify/
├── .nojekyll
├── index.html                 # 工程可信验证中心入口页
├── README.md
├── standards/
│   ├── verification-standard.md   # 工程验证标准（六项强制内容）
│   ├── status-definitions.md      # 状态定义与 PASS 范围
│   ├── evidence-standard.md       # 证据链与版本追溯
│   └── units-and-boundaries.md    # 单位与边界条件规范
└── registry/
    ├── projects.json              # 工程项目登记与统一验证事实卡字段（仅公开字段）
    └── SHA256SUMS                 # 公开文件 SHA-256 清单（构建脚本对实际字节计算）
```

## 部署要点（三条坑，务必遵守）

1. **base path**：纯静态单页、相对路径，无需额外配置。若改用框架须设子路径 base。
2. **`.nojekyll`**：必须保留。
3. **不在此 repo 设置 Custom domain**：否则 `sinoshop-open.github.io/oceanverify/` 会 301 跳转导致路由断链；自定义域统一在 Cloudflare 侧管理。

## 统一页脚

本页底部使用全站统一页脚，数据源：`webpage_manifesto_work/_nav/global_footer.html`。
修改页脚请改该数据源，再重新生成本页。

## 历史

V2.0 为增量升级，历史版本保留不删。

## V2.1 新增（相对 V2.0）

- E4 修正为「验证声明符合性」，新增 A/B 双轴（工程成熟度 E1–E5 / 证据可信度 P1–P5）。
- 新增可点标准文件导航、验证记录格式标准（verification.json 五状态）、
  哈希存证五要素、独立审查角色、失败与边界展示原则。
- 新增公开可核验验证记录：SINOSFT 512 项（15 支脚本 / 退出码 0）、SINOTIDE 35 项、
  BEIDOU7 19,720 行判定矩阵。SINOPORT MANIFEST 声明 361 项与实测不一致，如实标注不计入实测。
- 全部维持零实现层参数、零内部开发状态、零源码下载的公开边界。

## V2.2 新增（相对 V2.1，方法层制度升级）

- 新增等级门槛（E1–E5 最低必需证据与升级条件）、E/P 5×5 矩阵与组合合理性规则，
  区分数值求解 Verification 与物理模型 Validation。
- 新增双层状态模型（执行状态与判定结果分离、五状态字段）。
- 新增主张—证据双向追溯接口、R1/R2/R3 三类独立审查标准、标准版本兼容规则。
- 新增 `schemas/run-manifest.schema.json` 与 `schemas/verification.schema.json`
  正式 JSON Schema；统计字段由运行器填入，不含实现参数。
- 新增六层开放式架构说明、八模块公开接口、六项自身验收测试与回归/变更影响测试。
- 修正 BEIDOU7「静水浮力平衡」恒真占位口径为未评估；SINOSFT 验证入口改指公开验证仓库。
- 全部维持零实现层参数、零内部开发状态、零源码下载的公开边界。

## V2.3 新增（相对 V2.2，网页内容与信息架构优化）

- 首屏重构为门户型：四指标（7 规范性标准 / 2 机器可读 Schema / E1–E5 / P1–P5）与四个入口按钮。
- 新增 Release Integrity Dashboard（发布完整性仪表板）：浏览器实时读取 GitHub 公开 API
  展示 Engine Version、Git Commit、Release Tag、CI 状态与原始运行链接、Traceability、
  Evidence Integrity、Documentation Sync 一致性；读取失败显示「未获取 / 未核验」，不手抄测试数字。
- 标准与格式文件按用途三分组：规范性标准（7）/ 机器可读 Schema（2）/ 辅助实施文件（7）。
- 双轴模型增加 5×5 记录矩阵示意；状态模型拆为执行状态与判定结果两块并列出五个状态字段。
- 新增「已知限制与验证边界」区块（J02 待评估、SINOPORT 361 MANIFEST 未实测、BLOCKED 外推规则等）。
- 顶部新增三站统一导航：OceanVerify · 验证制度 / BEIDOU7 · 公开方法案例 / Engine · 执行引擎仓库。
- 全部维持零实现层参数、零内部开发状态、零源码下载的公开边界。
- 配套：BEIDOU7 公开方法页同步更新（独立案例首屏、四引擎与矩阵卡片、J02 未评估提示、
  边界四块说明、去除无运行日志支持的「15 分钟」耗时宣称、统一导航）。

## V2.8 新增（相对 V2.7）
- 首页第 14 节「双语发布完整性与跨仓契约」：展示 OVC-06A–F（单一双语内容源、五层语言门禁、远端核对与事实一致性）与 OVC-07（外部发布摘要锚点）。
- 实时读取引擎仓公开状态（提交、版本、CI）；不可达或无记录显示未获取 / NOT_AVAILABLE，不手工标记完成。
- 明确边界：双语一致性与发布锚点只描述软件与证据层；Gitee 远端发布分支须经真实远端读取确认，否则保持 BLOCKED。
- 判定口径仅使用 MATCH / MISMATCH / INDETERMINATE / BLOCKED。

## V2.6 新增（相对 V2.5）

- 六项能力表新增「CI 状态（该提交）」逐项列：每行读取该能力源码路径最近一次提交
  （`commits?path=`）对应的公开工作流运行（`actions/runs?head_sha=`），无运行记录显示
  `NOT_AVAILABLE`，不手工标记完成；保留 main 最新提交与 CI 状态总览。
- 修复能力表接口文档相对链接失效问题：改为指向引擎仓库
  `SINOSHOP-OPEN/oceanverify-engine` 的 `standards/*.md` 公开文件（replay-contract、
  signature-envelope、analysis-layers）。
- 新增「13 / 独立审查与证据保障（Independent Audit & Evidence Assurance）」区块：
  列出引擎 V1.2.8 审计检查 R6-01–R6-05，并链接公开标准 `standards/public-audit.md`、
  能力登记表 `registry/capabilities.json` 与审计报告 `reports/public_audit_v1.2.8.json`
  等公开证据；状态为 `AUDIT_PASS` / `AUDIT_FAIL` / `NOT_AVAILABLE`，由脚本实跑计算，
  报告 `review_status` 始终为 `NOT_REVIEWED`。
- 边界声明：审计由仓库脚本执行，不是第三方审计意见或认证；CI success 仅表示软件构建与
  测试步骤完成，不等于工程技术验证通过；`AUDIT_PASS` 不是工程 PASS。
- 引擎对应版本：V1.2.8（独立审计与证据保障，功能冻结，不新增分析算法）。
- BEIDOU7 公开方法页同步补充「不自动继承其他模块验证结论或 CI 状态」声明。

## V2.5 新增（相对 V2.4）

- 新增「12 / 公开方法能力（Verification Capabilities）」区块：OVE-13 独立复算、OVE-17 签名信封、OVE-14 不确定性分析、OVE-15 收敛分析、OVE-16 多模型交叉比较、OVE-18 公开仪表板白名单六项入口。
- 每项只展示公开接口文档、源码路径、最新源码 Commit（实时读 GitHub API）、测试记录来源、公开适用范围与限制声明；状态读取失败或暂无公开记录时显示「未获取」或 `NOT_AVAILABLE`，不手工标记完成。
- 统一免责声明：上述能力验证的是软件执行、数值分析方法、证据完整性及比较流程，不构成工程物理有效性、结构安全性或法规符合性的证明。
- 引擎对应版本：V1.2.5（OVE-13/17）、V1.2.6（OVE-14/15/16/18）、V1.2.7（签名+复算整合、JSON CLI、远端 tarball 复跑、证据清单）。

## V2.4 新增（相对 V2.3，P1 证据服务建设）

- 新增 **Publication Integrity（发布页与源文件一致性）**：浏览器取回本页部署 HTML 与
  GitHub 源文件 `index.html`，分别对 `main` 区域正文做空白规范化后计算 SHA-256 并比对，
  显示 Source Commit、Source File SHA-256、Page Text SHA-256、Deployment Check、Cache Status
  与 Checked At；不一致显示 MISMATCH，读取失败显示未获取 / 未核验。
- 新增 **统一验证事实卡**：四个项目使用同一结构（验证范围 / 证据类型 / 公开计数 / E-P 等级状态 /
  未被公开证据确立 / 未评估事项 / 证据入口）；`registry/projects.json` 升 schema 1.1，
  页面脚本现场读取登记表核对计数并显示登记表现场计算的 SHA-256。
- 明确 E/P 等级政策：等级不由测试数量推算，未发布经独立审查的等级结论时标注
  `NOT_ASSIGNED_PUBLICLY`；事实卡只读已审查记录。
- 新增 **公开证据下载中心**：按类别列出可直接下载的标准、Schema、登记表、追溯接口、
  摘要清单与引擎仓库；给出证据记录字段口径（Signature Status = NOT_SIGNED）与
  本机校验摘要步骤（`sha256sum` / `Get-FileHash`）。
- 新增 **外部独立复算指南**：四步流程与 `INDEPENDENT_REPLAY` 记录模板，
  `replay_result` / `review_status` 初始值固定为 `NOT_REVIEWED`。
- 新增 **失败记录与验证限制**（六类：NOT_ASSESSED / NOT_MEASURED / INSUFFICIENT_EVIDENCE /
  REPRODUCTION_MISMATCH / OUT_OF_SCOPE / REJECTED_CLAIM），登记本站真实情形，不删除历史。
- 新增 `registry/SHA256SUMS`：覆盖 index.html、README.md、登记表、Schema 与标准文件。
- 全部维持零实现层参数、零内部开发状态、零源码下载的公开边界。

## 跨仓规则契约与共享语料

- 公开层风险规则契约：`standards/public-risk-rule-contract.json`。契约只定义规则类别与
  排除边界，不含任何项目专有数值、实现特征或标定常量。
- 类别覆盖与行为覆盖分离：门禁声明实现了哪些类别；检测行为由共享语料
  `tests/contract-fixtures/` 判定，制度层与引擎层必须在同一语料上产生相同的结果摘要。
- 摘要锚：契约与语料的期望摘要固定在门禁源码内，任何契约或语料改动都会以门禁源码
  diff 的形式出现；`tools/verify_contract_mirror.py` 另行要求两仓副本逐字节一致。
- 规范化口径：UTF-8、拒绝 BOM 与重复键、键排序、紧凑分隔符、sha256 小写十六进制。
- 版本治理：`standards/public-risk-rule-contract.lock.json` 记录规范源仓库、提交与路径；
  `tools/verify_contract_version.py` 独立校验版本单调性、锁摘要、规范源字节一致性与基线比较
  （内容变化必须升版、语义变化必须升主版本、格式或结构变化必须升 schema_version、
  只升版本不改内容判为需人工复核）。规范源为引擎仓，制度层只消费已发布版本。
- 负向测试：`tools/contract_negative_tests.py` 对十五种篡改逐一要求被拒绝。
- 差分报告：`reports/contract_conformance.json` 记录契约版本、契约摘要、语料摘要、
  每个用例命中的类别与结果摘要，不含语料原文；两仓报告必须逐字节一致。
- 复算命令：`python gate_v22.py`、`python tools/contract_conformance.py`、
  `python tools/verify_contract_version.py`、`python tools/contract_negative_tests.py`、
  `python tools/verify_contract_mirror.py --self SINOSHOP-OPEN/oceanverify`。

## 外部工程师公开验证入口

- 方法与证据边界：[docs/public-verification.md](docs/public-verification.md)。
- 一键复算：`python tools/verify_public.py`；带发布物复算时加 `--with-release`。
- 差分证据分为两层：`reports/release/conformance-payload.json` 两仓必须完全一致，
  `reports/release/execution-attestation.json` 记录各仓执行身份，不应逐字节一致。
- 可信基线：`standards/contract-baseline.lock.json`；校验工具清单：
  `standards/verification-tool-manifest.json`；测试集锁与历史：
  `tests/contract-fixtures/fixture_baseline.lock.json` 与 `history/`。
- 不可达或被篡改的证据一律判为 `INDETERMINATE` / `BLOCKED`，不降级为通过。

## 第三方独立复现入口

- 指南：[verify/REPRODUCE.md](verify/REPRODUCE.md)；锚点结构：[verify/anchor.schema.json](verify/anchor.schema.json)；
  逐文件树清单结构：[verify/tree-manifest.schema.json](verify/tree-manifest.schema.json)。
- 一键复现：`python verify/reproduce.py --anchor /path/to/your-anchor.json`。
- 仅用标准库：无需安装任何依赖包，不读取也不发送任何凭据。
- 锚点必须来源于被验证归档之外；置于归档内部的锚点属自证，一律拒收。
- 锚点绑定两个互相独立的来源：来源 A 描述被复现的内容（仓库、完整提交、归档摘要、
  内容树摘要），来源 B 描述证据基线（仓库、完整提交、基线内容树摘要、逐文件树清单摘要）。
  两个提交都是完整提交标识，基线无法取得或无法确认其提交归属时判为 `INDETERMINATE`。
- 复现器依次完成：取得已发布归档 → 计算内容树摘要 → 独立取得证据基线 →
  与已发布的逐文件树清单逐文件比对 → 在解包副本内重跑公开检查 →
  重新计算各摘要 → 与验证方锚点逐项比对。
- 内容树摘要按固定规则计算：路径规范化、剥离端点相关的归档根目录、拒绝链接与路径穿越，
  因此同一提交在不同下载端点得到同一摘要。
- 第三方复现结果登记：[registry/reproductions/](registry/reproductions/)。记录由实际执行复现的
  一方提交，发布方不得代第三方填写结论；状态只用 `MATCH` / `MISMATCH` / `INDETERMINATE` /
  `BLOCKED`，`PASS` 不作为取值；环境摘要不得携带凭据、私有主机路径与私有网络细节。
- 判定口径为 `MATCH` / `MISMATCH` / `INDETERMINATE` / `BLOCKED`。`MATCH` 仅表示
  重新计算的摘要与验证方提供的锚点一致，不是审查意见，不代表工程有效性，不构成安全声明，
  也不构成对发布者可信度的背书。
