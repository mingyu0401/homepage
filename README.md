# 明雨的个人主页

会动的个人网站：星空粒子、流星、流光描边、打字机、滚动显现，动画全部手写，零依赖。

![preview](assets/preview.png)

直接打开 `index.html` 即可运行，或部署到任意静态托管。

## 自动统计

首页的「N 个开源项目」和「最新项目 + 版本号」来自 `data/stats.json`，由 GitHub Actions 每 3 天刷新一次（`.github/workflows/stats.yml`）。

统计规则：排除本仓库、fork、归档仓库，以及 `.github/workflows/stats.yml` 里 `EXCLUDE` 列出的仓库；「最新项目」取 `pushed_at` 最新者，版本号优先用最新 release 的 tag，其次用最新 tag。

需要手动刷新时，在 Actions 页面运行 `Update stats` 工作流即可。

