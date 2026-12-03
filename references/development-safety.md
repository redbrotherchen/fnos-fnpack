# fnOS 应用开发与审查要点

本文件是从社区开源开发技能的工程原则与安全审查清单中提炼的按需参考。它不替代飞牛官方文档，也不替代 `fnpack build` 或真机测试。

## 1. 先定运行模型

生成或修改代码前，先把应用归入一种模型：

- **静态 CGI / index.cgi**：静态页、极轻量页面，无 WebSocket、无常驻后端、无长耗时接口；希望复用 NAS 登录态和当前域名。
- **独立端口服务**：已有 HTTP 服务，不需要复用 NAS 登录态；注意端口暴露面与访问控制。
- **统一网关**：需要常驻服务、API、WebSocket、同域回调，或需要 `X-Trim-*` 用户上下文；服务监听 Unix Socket。
- **Docker 项目**：多服务编排、数据库/缓存/受控容器环境；确认镜像架构、挂载、权限、升级与持久化。

不要因为“部署方便”默认选 Docker；也不要把需要 WebSocket 或长连接的应用塞进 CGI。

## 2. 最小权限

- `config/privilege` 默认 `run-as=package`；root 只用于无法替代的特权准备，长期服务应降权运行。
- `join-groups` 每一项都要有明确硬件/资源理由。
- `config/resource` 只声明实际使用的 `api-scope`、`data-share`、`usr-local-linker`、`docker-project`；不要把应用内部数据目录暴露成共享目录。
- 服务只监听必要的端口或 Unix Socket；内部管理接口不要无认证绑定到所有网卡。
- `platform=all` 只用于真正没有架构相关二进制、镜像或原生依赖的包。

## 3. API Scope 与 Token

后端调用开放 API 时：

- 只在服务端调用 `/api/v1/trimapp`，浏览器代码不得直连。
- 通过 Unix Socket 调用，`Authorization` 使用 `TRIM_API_TOKEN`。
- 每次从当前进程环境读取 Token；不写入数据库、文件、缓存、配置、日志、错误信息、URL 或前端 bundle。
- 后端对允许调用的 `req` 使用白名单，不接受前端任意透传。
- 检查 HTTP 状态、响应 `code` 和 `msg`；记录 `reqId`，但日志不包含 Token、敏感路径内容或用户密钥。
- `401` 优先排查 Token，`403` 优先排查 Scope；诊断信息不要输出 Token。

## 4. 用户身份与业务授权

- 统一网关应用的用户身份只来自 `X-Trim-Userid`、`X-Trim-Isadmin`、`X-Trim-Username`。
- 不信任请求体、查询参数、Cookie、自定义 Header 或 WebSocket 消息中的 UID / 管理员标记。
- WebSocket 建连时绑定网关 UID，后续消息不允许切换身份。
- 网关登录态不等于应用业务权限；管理接口要显式检查管理员身份。
- 每条业务记录要与当前用户或明确的共享策略绑定。

## 5. 文件授权与 ACL

| 场景 | Scope | 要点 |
| --- | --- | --- |
| 管理员共享授权 | `trim.file.sharedAccess` | 面向所有用户共享的固定目录，只有管理员可操作，只支持目录授权 |
| 用户个人授权 | `trim.file.userAccess` | 面向每个用户不同的目录/文件，按可信 UID 查询；授权结果不会出现在目录查询接口 |
| ACL 检查 | `trim.file.userAcl` | 列表/预览/下载前查 `readable`，写入前查 `writable`，删除前查 `deletable` |
| 语义路径展示 | `trim.file.path` | 调用 `trim.file.convertPath`，并传当前界面语言，不直接暴露内部存储路径 |

注意：

- “应用拥有访问路径”不等于“所有登录用户都有访问权”。
- ACL 为 `false`、路径不存在或检查失败时一律默认拒绝。
- "目录已授权"也不能代替当前用户的 ACL 检查。

## 6. 路径安全

仅检查字符串里是否包含 `..` 不够。推荐流程：

1. 拒绝空路径、NUL 字节、异常编码和不支持的路径类型。
2. 对允许根目录和目标路径做规范化或真实路径解析。
3. 确认目标路径等于允许根目录，或位于允许根目录之下。
4. 处理符号链接，防止从允许目录逃逸；写入目标的父目录也要同样验证。
5. 再检查当前用户对具体操作的 ACL。
6. 文件类型、大小、数量、扩展名只能作为附加限制，不替代路径边界。

伪代码：

```text
allowed = realpath(authorized_root)
target  = realpath(candidate)
require target == allowed OR target startsWith(allowed + pathSeparator)
require user ACL permits requested operation
```

不要把路径直接拼进 shell 命令；必须调用外部程序时用参数数组，不用 `sh -c` 拼接。

## 7. CGI 与统一网关

**CGI**

- 只处理轻量普通 HTTP 请求。
- 不用于 WebSocket、长耗时、高流量或复杂 API。
- 正确返回状态码和 MIME。
- 路径映射必须做真实路径边界检查。
- 不执行请求参数。

**统一网关**

- `gatewayPrefix` 使用稳定的 `/app/{appname}` 路径。
- `gatewaySocket` 只填文件名，Socket 文件放 `TRIM_APPDEST`。
- 服务启动前移除陈旧 Socket，停止时清理 Socket 和 PID。
- Socket 文件权限只允许必要主体访问。
- HTTP 和 WebSocket 路由都位于声明前缀。
- OAuth / 回调路由尽量窄，只允许必要方法和参数。
- `protocol` / `port` 不参与网关路由判断。

## 8. 前端授权与 JS SDK

使用 `@trimjs/web-app` 时：

- `manifest` 设置 `micro_app=true`。
- 文件选择/授权前判断运行环境；独立浏览器场景必须由用户点击触发授权。
- 授权回调使用不可预测的 `state` 并校验；`postMessage` 使用精确的 `window.location.origin`。
- 回调 URL 不放敏感数据；原页面保留手动刷新授权状态入口。
- `$on('os/theme')`、`$on('os/language')` 只在受支持的 Web 宿主使用。
- 外部 URL 做协议白名单，通常只允许 `https:`。

## 9. 升级、卸载与数据

- 配置放 `TRIM_PKGETC`，持久数据放 `TRIM_PKGVAR` / `TRIM_PKGHOME`，临时文件放 `TRIM_PKGTMP`。
- 升级迁移要有版本判断、备份或事务策略；失败可恢复，不留下新旧格式混用。
- 卸载只删除应用拥有且用户明确选择删除的数据；外部共享目录默认保留。
- 数据库和中间件使用应用命名空间，避免跨应用冲突。
- 不删除应用目录之外未明确拥有的数据。

## 10. 生命周期目录边界

- 原生项目用 `fnpack create <appname>`，不要加 `--template`；Docker 项目才加 `--template docker`；创建后不要删除模板自带文件或目录，只修改或新增。
- `install_callback` 阶段才生成框架环境变量目录；涉及安装目录、环境变量和安装后初始化的逻辑放这里。
- 常规输出优先 stdout / stderr；用户可见的失败原因写入 `TRIM_TEMP_LOGFILE`，不自建长期日志文件。
- 只删除应用自己创建的目录。`TRIM_APPDEST`、`TRIM_PKGETC`、`TRIM_PKGVAR`、`TRIM_PKGHOME`、`TRIM_PKGMETA`、`TRIM_PKGTMP` 等框架目录绝不 `rm -rf`，用户数据删除通过 `wizard/uninstall` 收集选择。
- 非守护进程可用模板 PID 文件让框架周期探测；自带守护进程要检测自身 status 或实际 PID；停止时优雅退出并清理 PID / Socket。

## 11. 运行时、依赖与中间件

- `install_dep_apps` 只声明直接依赖；多个依赖从右到左就绪；依赖检查不递归，自己用到的都要直接声明。
- Redis / MinIO / RabbitMQ 等中间件通常监听本机标准端口；数据库、桶、队列、key 使用应用命名空间；密钥通过向导或环境变量注入，不硬编码。
- Python / Node.js / Java 等运行时以依赖形式声明；调用前把对应运行时的 `target/bin` 加入 `PATH`；Python 用 venv 隔离应用依赖。
- 外部服务不可用、配置错误或资源不足时，向用户报告清晰错误，不要静默失败。

## 12. 审查输出格式

按严重度输出问题，并给出可验证的最小修复：

```text
严重度：阻断 / 高 / 中 / 低
位置：path/to/file:line
问题：一句话描述
影响：可导致什么
证据：相关配置或代码行为
修复：最小、具体、可验证的修改
验证：修复后如何测试
```

严重度参考：

- **阻断**：安装失败、越权、Token 泄露、任意文件访问/命令执行、数据破坏。
- **高**：权限过宽、身份信任错误、升级不可逆、网关或 Socket 暴露错误。
- **中**：错误处理、兼容性、幂等、端口、资源声明问题。
- **低**：可维护性、命名、用户体验、日志和文档问题。
