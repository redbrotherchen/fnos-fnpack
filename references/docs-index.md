# 飞牛应用开放平台文档索引

> 来源：官方 <https://developer.fnnas.com/llms.txt>（抓取于 2026-12-03）。
> 本目录的 `*.md` 是官方文档的 Markdown 原文快照；下表用于快速找到对应官方页面。

## Developer Documentation - Overview

- [欢迎加入](https://developer.fnnas.com/docs/guide/index.md)（本地 `guide__index.md`）

## Developer Documentation - AI Development

- [AI 辅助开发](https://developer.fnnas.com/docs/ai-guide/index.md) — 将开发文档和开放 API 提供给 AI 编程助手（本地 `ai-guide__index.md`）

## Developer Documentation - FAQ

- [常见问题](https://developer.fnnas.com/docs/faq/index.md) — 应用开发、权限、上架审核中的常见问题（本地 `faq__index.md`）

## Developer Documentation - Changelog

- [更新日志](https://developer.fnnas.com/docs/update-log/index.md) — 查看开发文档和开放 API 的主要更新记录（本地 `update-log__index.md`）

## Developer Documentation - Quick Start

- [准备工作](https://developer.fnnas.com/docs/quick-started/prerequisites/index.md) — 在开发飞牛 fnOS 应用前，准备测试设备、开发机、访问权限和工具（本地 `quick-started__prerequisites.md`）
- [创建应用](https://developer.fnnas.com/docs/quick-started/create-application/index.md) — 创建一个最小飞牛 fnOS 应用包（本地 `quick-started__create-application.md`）
- [测试应用](https://developer.fnnas.com/docs/quick-started/test-application/index.md) — 安装并验证飞牛 fnOS 应用包（本地 `quick-started__test-application.md`）
- [应用签名](https://developer.fnnas.com/docs/quick-started/app-signing/index.md) — 申请开发者证书并使用 fnpack 签名应用包（本地 `quick-started__app-signing.md`）
- [上架应用](https://developer.fnnas.com/docs/quick-started/publish-application/index.md) — 通过开发者中心上传签名应用包、提交审核并发布上线（本地 `quick-started__publish-application.md`）

## Developer Documentation - Core Concepts

- [应用框架](https://developer.fnnas.com/docs/core-concepts/framework/index.md) — 理解飞牛 fnOS 应用目录和生命周期（本地 `core-concepts__framework.md`）
- [Manifest](https://developer.fnnas.com/docs/core-concepts/manifest/index.md) — 定义应用元数据、兼容范围和运行方式（本地 `core-concepts__manifest.md`）
- [环境变量](https://developer.fnnas.com/docs/core-concepts/environment-variables/index.md) — 使用运行时提供的环境变量（本地 `core-concepts__environment-variables.md`）
- [应用权限](https://developer.fnnas.com/docs/core-concepts/privilege/index.md) — 定义应用运行用户和权限模型（本地 `core-concepts__privilege.md`）
- [应用资源](https://developer.fnnas.com/docs/core-concepts/resource/index.md) — 声明应用资源和系统集成（本地 `core-concepts__resource.md`）
- [应用入口](https://developer.fnnas.com/docs/core-concepts/app-entry/index.md) — 定义用户打开和访问应用的方式（本地 `core-concepts__app-entry.md`）
- [统一网关](https://developer.fnnas.com/docs/core-concepts/gateway-registration/index.md) — 通过统一网关注册应用路由并使用网关鉴权（本地 `core-concepts__gateway-registration.md`）
- [用户向导](https://developer.fnnas.com/docs/core-concepts/wizard/index.md) — 定义安装、升级、卸载和配置表单（本地 `core-concepts__wizard.md`）
- [应用依赖](https://developer.fnnas.com/docs/core-concepts/dependency/index.md) — 声明应用依赖（本地 `core-concepts__dependency.md`）
- [中间件服务](https://developer.fnnas.com/docs/core-concepts/middleware/index.md) — 在飞牛 fnOS 应用中使用中间件服务（本地 `core-concepts__middleware.md`）
- [运行时环境](https://developer.fnnas.com/docs/core-concepts/runtime/index.md) — 使用打包运行时环境（本地 `core-concepts__runtime.md`）
- [图标](https://developer.fnnas.com/docs/core-concepts/icon/index.md) — 准备应用图标（本地 `core-concepts__icon.md`）

## Developer Documentation - Application Examples

- [Native 应用案例](https://developer.fnnas.com/docs/examples/native/index.md) — 从零创建一个可运行的 Native 应用包（本地 `examples__native.md`）
- [Docker 应用案例](https://developer.fnnas.com/docs/examples/docker/index.md) — 从零创建一个可运行的 Docker 应用包（本地 `examples__docker.md`）

## Developer Documentation - CLI Tools

- [appcenter-cli](https://developer.fnnas.com/docs/cli/appcentercli/index.md) — 通过命令行管理应用安装和测试（本地 `cli__appcentercli.md`）
- [fnpack](https://developer.fnnas.com/docs/cli/fnpack/index.md) — 创建和打包飞牛 fnOS 应用（本地 `cli__fnpack.md`）

## Open API - Overview

- [概述](https://developer.fnnas.com/api/overview/index.md) — 了解应用中心开放能力的范围、接入对象和文档组织方式（本地 `api__overview.md`）

## Open API - Calling Conventions

- [调用方式](https://developer.fnnas.com/api/calling/index.md) — 前端 JS SDK 和后端 API 的通用调用规则（本地 `api__calling.md`）

## Open API - Platform Configuration

- [平台配置](https://developer.fnnas.com/api/platform-config/index.md) — 读取宿主语言、主题、系统版本和格式配置（本地 `api__platform-config.md`）

## Open API - Authorization and Files

- [授权与文件概览](https://developer.fnnas.com/api/authorization/overview/index.md) — 文件授权能力总览，以及相关文件能力入口（本地 `api__authorization__overview.md`）
- [应用共享授权路径](https://developer.fnnas.com/api/authorization/shared-access/index.md) — 向管理员申请应用共享目录授权，并通过后端 API 查询或删除授权结果（本地 `api__authorization__shared-access.md`）
- [用户个人授权路径](https://developer.fnnas.com/api/authorization/user-access/index.md) — 向当前用户申请目录或文件授权，并查询或删除目录授权结果（本地 `api__authorization__user-access.md`）
- [文件权限检查](https://developer.fnnas.com/api/authorization/file-acl/index.md) — 检查指定用户对文件或目录的读、写、删除权限（本地 `api__authorization__file-acl.md`）
- [路径转换](https://developer.fnnas.com/api/authorization/path-convert/index.md) — 把系统内部路径转换成适合展示给用户看的语义化路径（本地 `api__authorization__path-convert.md`）

## Open API - Page Capabilities

- [页面路由](https://developer.fnnas.com/api/page/routing/index.md) — 通过 JS SDK 打开文件、文件详情、文件管理器、应用设置页或外部 URL（本地 `api__page__routing.md`）
- [页面交互](https://developer.fnnas.com/api/page/ui/index.md) — 应用前端与宿主页面之间的交互能力（本地 `api__page__ui.md`）

## Open API - Error Codes

- [错误码](https://developer.fnnas.com/api/error-codes/index.md) — 应用中心开放能力的常见错误码和处理建议（本地 `api__error-codes.md`）

## 本地快照对应关系

| 本地文件 | 官方页面 |
| --- | --- |
| `ai-guide__index.md` | https://developer.fnnas.com/docs/ai-guide/index.md |
| `api__authorization__file-acl.md` | https://developer.fnnas.com/api/authorization/file-acl/index.md |
| `api__authorization__overview.md` | https://developer.fnnas.com/api/authorization/overview/index.md |
| `api__authorization__path-convert.md` | https://developer.fnnas.com/api/authorization/path-convert/index.md |
| `api__authorization__shared-access.md` | https://developer.fnnas.com/api/authorization/shared-access/index.md |
| `api__authorization__user-access.md` | https://developer.fnnas.com/api/authorization/user-access/index.md |
| `api__calling.md` | https://developer.fnnas.com/api/calling/index.md |
| `api__error-codes.md` | https://developer.fnnas.com/api/error-codes/index.md |
| `api__overview.md` | https://developer.fnnas.com/api/overview/index.md |
| `api__page__routing.md` | https://developer.fnnas.com/api/page/routing/index.md |
| `api__page__ui.md` | https://developer.fnnas.com/api/page/ui/index.md |
| `api__platform-config.md` | https://developer.fnnas.com/api/platform-config/index.md |
| `cli__appcentercli.md` | https://developer.fnnas.com/docs/cli/appcentercli/index.md |
| `cli__fnpack.md` | https://developer.fnnas.com/docs/cli/fnpack/index.md |
| `core-concepts__app-entry.md` | https://developer.fnnas.com/docs/core-concepts/app-entry/index.md |
| `core-concepts__dependency.md` | https://developer.fnnas.com/docs/core-concepts/dependency/index.md |
| `core-concepts__environment-variables.md` | https://developer.fnnas.com/docs/core-concepts/environment-variables/index.md |
| `core-concepts__framework.md` | https://developer.fnnas.com/docs/core-concepts/framework/index.md |
| `core-concepts__gateway-registration.md` | https://developer.fnnas.com/docs/core-concepts/gateway-registration/index.md |
| `core-concepts__icon.md` | https://developer.fnnas.com/docs/core-concepts/icon/index.md |
| `core-concepts__index-cgi.md` | （官方已下线，见文件内说明） |
| `core-concepts__manifest.md` | https://developer.fnnas.com/docs/core-concepts/manifest/index.md |
| `core-concepts__middleware.md` | https://developer.fnnas.com/docs/core-concepts/middleware/index.md |
| `core-concepts__privilege.md` | https://developer.fnnas.com/docs/core-concepts/privilege/index.md |
| `core-concepts__resource.md` | https://developer.fnnas.com/docs/core-concepts/resource/index.md |
| `core-concepts__runtime.md` | https://developer.fnnas.com/docs/core-concepts/runtime/index.md |
| `core-concepts__wizard.md` | https://developer.fnnas.com/docs/core-concepts/wizard/index.md |
| `examples__docker.md` | https://developer.fnnas.com/docs/examples/docker/index.md |
| `examples__native.md` | https://developer.fnnas.com/docs/examples/native/index.md |
| `faq__index.md` | https://developer.fnnas.com/docs/faq/index.md |
| `guide__index.md` | https://developer.fnnas.com/docs/guide/index.md |
| `quick-started__app-signing.md` | https://developer.fnnas.com/docs/quick-started/app-signing/index.md |
| `quick-started__create-application.md` | https://developer.fnnas.com/docs/quick-started/create-application/index.md |
| `quick-started__prerequisites.md` | https://developer.fnnas.com/docs/quick-started/prerequisites/index.md |
| `quick-started__publish-application.md` | https://developer.fnnas.com/docs/quick-started/publish-application/index.md |
| `quick-started__test-application.md` | https://developer.fnnas.com/docs/quick-started/test-application/index.md |
| `update-log__index.md` | https://developer.fnnas.com/docs/update-log/index.md |

> `development-safety.md` 是开源技能提炼的开发与审查要点，非官方快照。
