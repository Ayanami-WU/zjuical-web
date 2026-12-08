# ZJU Calendar Service

浙江大学课表、考试与附加 ICS 的多用户日历订阅服务。网页管理、后台刷新和 PostgreSQL 存储在本仓库独立维护。

- 私有订阅链接和独立管理身份；支持撤销、重置与删除。
- 接收教务专用会话，或用户在手机本机采集的课表快照；服务不接收统一认证密码。
- 上传 ICS 文件或添加托管 HTTPS ICS 链接，合并到已有订阅，更新时保留订阅 URL。
- PostgreSQL 为正常运行的必需存储，支持数据库 TLS、原生 Web mTLS、精确 Peer URI 校验及可选标准 OTEL 追踪。

认证路径、手机采集、配置变量、迁移和接口见[服务文档](docs/docker-service.md)。手机采集需要用户主动重新上传；教务会话过期需要重新授权。当前不支持研究生考试和服务版待办，手机实机兼容性仍需验证。

## 本机开发

```sh
git clone https://github.com/Ayanami-WU/zjuical-service.git
cd zjuical-service
python3 tools/init_service.py --new-install
docker compose up -d --build
```

仅首次安装运行初始化命令。该示例只监听回环地址，并显式关闭开发数据库 TLS；平台环境使用独立部署仓库提供的资源与注入文件，不使用本机配置。

## 发布与部署

PR 执行源码、JavaScript、镜像、真实 PostgreSQL/TLS 和原生 mTLS 检查，不发布镜像。仅本仓库 `main` 成功构建后发布 `ghcr.io/ayanami-wu/zjuical-service`，附带来源签名与 `published-image.json` / `.env`。

部署采用校验过来源的不可变 `@sha256:` digest，先预生产验收，再将同一 digest 晋级生产。服务 CI 不直接部署平台，不包含学校凭据、真实课表或环境密钥。仓库、工作流与制品来源必须一致，不能沿用原仓库镜像的发布证明。

## 验证

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -q
node --test tests/*.test.mjs
ruff check server tools tests ci
```

离线通过不代表真实 PostgreSQL、TLS 或平台部署通过；集成验证只使用专用可重置的 `zjuical_qa` 库，配置要求见[服务文档](docs/docker-service.md#验证)。

## 来源与许可证

本项目从 [Ayanami-WU/zju-ical-py_Beta](https://github.com/Ayanami-WU/zju-ical-py_Beta) 的订阅服务功能分支独立，保留完整提交历史、上游署名及 [LGPL-2.1 许可证](LICENSE)。源流及分拆记录见 [THIRD_PARTY.md](THIRD_PARTY.md)。原仓库继续维护 CLI；这里保留的共享转换代码与兼容脚本用法见 [CLI 文档](docs/cli.md)。

本服务仍处于测试阶段，课表正确性与时效性需以学校安排为准。托管服务会加密保存教务专用会话与日历缓存，部署者持有数据库和加密主密钥；使用前请确认信任该部署者。
