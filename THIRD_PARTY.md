# 来源、署名与分拆记录

本仓库于 2026-12-08 从 [Ayanami-WU/zju-ical-py_Beta](https://github.com/Ayanami-WU/zju-ical-py_Beta) 的 `feat/external-subscription-preproduction` 分支独立，基线提交为 `2adbc2841d52b9d377a40b1b967e0d250e655ef1`。完整 Git 历史及作者记录保留，原仓库 main 未合并订阅服务。

本次分拆调整服务首页、仓库协作约定和发布来源，使用新仓库的 main 与独立 GHCR 包；不改变课程转换、订阅身份、数据库或认证逻辑。未来改动通过此仓库的 PR 与测试维护。

- [Xecades/zju-ical-py](https://github.com/Xecades/zju-ical-py)：保留其课表与考试导出实现及历史署名。
- [cxz66666/zju-ical](https://github.com/cxz66666/zju-ical)：原 ZJU-ICAL 项目，本实现的 Python 重构来源。
- [Celechron](https://github.com/Celechron/Celechron/blob/main/lib/http/zjuServices/grs_new.dart)：研究生系统 API 调用参考。
- [NeverRun-fe](https://github.com/5dbwat4/NeverRun-fe/blob/5805beead59994af3249e0a050f56454a228aafd/src/pages/first-time.vue)：Token 入口交互参考，未复制其代码。

沿用仓库原有 [GNU Lesser General Public License v2.1](LICENSE)。第三方依赖仍使用各自许可证。
