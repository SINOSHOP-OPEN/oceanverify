# oceanverify

> 工程可信验证 · ② 工程可信验证层 · SINOSHOP 开放生态

## 用途

数值仿真、物理判据、工程断言与可复算报告的统一展示入口。承接 BEIDOU7、SinoSFT、SinoTide、SinoPORT 等开源验证案例。

- GitHub Pages：`https://sinoshop-open.github.io/oceanverify/`
- 经 sinoshop-router 路由：`https://sinoshop.org/oceanverify/`

## 本地目录结构

```
oceanverify/
├── .nojekyll      # 空文件：防止 Jekyll 忽略下划线目录（框架场景必需）
├── index.html     # 入口页（当前为纯静态单页，相对路径零依赖）
└── README.md
```

## 部署要点（三条坑，务必遵守）

1. **base path**：本页为纯静态单页、资源用相对路径，无需额外配置。
   若后续改用 Vite / Astro / Next.js 等框架，必须设子路径 base：
   - Vite：`base: '/oceanverify/'`
   - Astro：`base: '/oceanverify'`，`site: 'https://sinoshop-open.github.io'`
   - Next.js 静态输出：`basePath: '/oceanverify'`，`assetPrefix: '/oceanverify/'`
2. **`.nojekyll`**：必须保留，否则框架生成的 `_astro` / `_next` 目录会被 Jekyll 忽略。
3. **不要在此 repo 设置 Custom domain**：一旦在 GitHub Pages 设置里填自定义域，
   `sinoshop-open.github.io/oceanverify/` 会 301 跳转，导致 sinoshop-router 转发断链。
   自定义域统一在 Cloudflare 侧管理。

## 统一页脚

本页底部使用全站统一页脚，数据源：`webpage_manifesto_work/_nav/global_footer.html`。
修改页脚请改该数据源，再重新生成本页，避免各站页脚不一致。

## 全站归类（四层）

| 层级 | 内容 | 入口 |
|---|---|---|
| ① 物理工程载体层 | SinoPORT / SinoSFT / SinoTide | sinoshop.org/port, /sft, /tide |
| ② 工程可信验证层 | BEIDOU7 / SinoSFT 开源验证 | open.sinoshop.org, sinoshop.org/oceanverify |
| ③ 智能运营网络层 | SINOSHOP Platform | sinoshop.org |
| ④ 人居生命层 | OceanLiving / 健康 / 护理 / 古籍 | sinoshop.org/oceanliving, ou.sinoshop.org |

> 本仓库由生成脚本产出，历史版本保留不删。
