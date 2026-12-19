# OceanVerify V2.1 · 工程可信验证中心

> ② 工程可信验证层 · SINOSHOP 开放生态 · V2.0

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
    └── projects.json              # 工程项目登记（仅公开字段）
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
