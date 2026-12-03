# 飞牛 fnOS 应用开发进阶参考（网关 / 入口 / 依赖 / 中间件 / 运行时 / 图标）

> 提炼自飞牛官方文档（developer.fnnas.com，2026-10 快照 v1.1.4）。本文件属于**手写层**（见 `GENERATION.md` 约定），逐篇原文可用 `scripts/sync-docs.py` 同步到 `references/upstream/`。

## 1. 访问模型选择（先决策，再写代码）

| 能力 | index.cgi | 统一网关 | 端口服务 |
| --- | --- | --- | --- |
| 简单静态页面 | 适合 | 支持 | 支持 |
| 常驻服务 | 不推荐（每请求起进程） | 适合 | 适合 |
| WebSocket | **不支持** | 支持 | 支持 |
| NAS 登录态 | 调用 CGI 前校验 | 转发前校验 + 提供 Header | 与登录态无关 |
| 性能 | 每次请求启动 CGI 进程 | 转发到长期运行服务 | 独立端口 |
| 常见路径 | `/cgi/ThirdParty/{appname}/index.cgi/` | `/app/{appname}` | `http://host:port` |

决策：静态页/轻量包 → CGI；常驻服务 + WebSocket + 复用系统域名 + 用户上下文 → **统一网关**；独立服务、不需要 NAS 登录态 → 端口服务（`manifest.service_port`）。

## 2. 统一网关（gateway-registration）

**工作方式**：① 应用在 `app/ui/config` 用 `gatewayPrefix` 注册公开路径 → ② 服务监听 `gatewaySocket` 声明的 Unix Socket → ③ 用户访问 `/app/{appname}` → ④ fnOS 校验用户会话 → ⑤ 转发到 `${TRIM_APPDEST}/{gatewaySocket}` → ⑥ 应用从 Header 读取可信用户上下文。

**入口配置**（`app/ui/config`）：

```json
{
  ".url": {
    "myapp.main": {
      "title": "My App",
      "icon": "images/icon_{0}.png",
      "type": "iframe",
      "protocol": "",
      "gatewayPrefix": "/app/myapp",
      "gatewaySocket": "app.sock",
      "url": "/app/myapp",
      "allUsers": true
    }
  }
}
```

**字段规则**：
- `gatewayPrefix`：必须为 `/app/{appname}` 或 `/app/{appname}/{customPath}`；版本间保持稳定；公开路径避免点号。
- `gatewaySocket`：只填 Socket 文件名（如 `app.sock`），文件须落在 `target`（`${TRIM_APPDEST}`）下。
- `protocol` / `port` 被网关入口忽略。使用网关时 manifest **无需** `service_port`，但需 `os_min_version`（国内版统一网关要求声明最低系统版本，如 `1.1.3100`）。

**用户 Header（可信身份上下文）**：

| Header | 说明 | 示例 |
| --- | --- | --- |
| `X-Trim-Userid` | 当前用户 UID | `1000` |
| `X-Trim-Isadmin` | 是否管理员 | `true` / `false` |
| `X-Trim-Username` | 用户名 | `admin` |

```js
function getGatewayUser(req) {
  return {
    uid: req.headers["x-trim-userid"],
    isAdmin: req.headers["x-trim-isadmin"] === "true",
    username: req.headers["x-trim-username"]
  };
}
```

网关只校验登录态，**业务鉴权仍是应用的责任**：用户只能访问自己的数据；管理接口校验 `X-Trim-Isadmin`；绝不信任客户端传来的用户 ID；WebSocket 连接建立后绑定 `X-Trim-Userid`；文件访问需标准化路径、拒绝 `..`、只从预期目录提供。

**WebSocket**：复用同一前缀与 Socket，建议放稳定子路径（`/app/myapp/ws`）：

```js
const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
const socket = new WebSocket(`${wsProtocol}//${window.location.host}/app/myapp/ws`);
```

**Docker 应用也可用网关**：把 `${TRIM_APPDEST}` 挂载进容器，让容器内服务在该目录下创建 Socket 文件。

## 3. 应用入口进阶（app-entry）

入口配置写在 `app/ui/config`（`desktop_uidir=ui` 时），定义在 `.url` 字段下；入口 ID 稳定且用 `appname` 前缀（如 `myapp.main`）；多入口时用 manifest 的 `desktop_applaunchname` 指定应用卡片打开的入口。

**字段表**：

| 字段 | 说明 |
| --- | --- |
| `title` | 入口名称 |
| `icon` | 相对 UI 目录的图标路径，`{0}` 代表尺寸（`images/icon_{0}.png`） |
| `type` | `iframe`（桌面窗口内） / `url`（浏览器标签/外部 WebView） |
| `protocol` | `http` / `https` / 空串（自适应） |
| `port` / `url` | 服务端口与路径；可引用向导变量 `${wizard_port}`、`${wizard_path}` |
| `allUsers` | 是否对所有用户可见 |
| `fileTypes` | 文件打开方式支持的扩展名（如 `["txt","md","json"]`） |
| `noDisplay` | 桌面隐藏入口但保留文件操作入口 |
| `control.accessPerm` | `editable` / `readonly` / `hidden`（应用设置中的入口设置行为） |

**管理员专用入口**：`allUsers=false` + `control.accessPerm=readonly`。
**文件打开方式**：`fileTypes` + `noDisplay=true`；用户从文件管理器打开时，URL 会追加 `path` 查询参数（如 `/edit?path=/vol1/...`）——**该 path 视为用户输入，读写前必须校验权限**。

入口设计原则：每个入口对应一个明确的用户任务；只声明真正支持的文件类型；仅管理员可见的应用同时用 `allUsers=false` 和 `readonly`。

## 4. index.cgi 轻量入口补充

- 适用：简单静态页、轻量包兼容场景。只处理普通 HTTP，**不支持 WebSocket**；每次请求启动 CGI 进程。
- 路径：`/cgi/ThirdParty/{appname}/index.cgi/`；`protocol`/`port` 被忽略，沿用当前访问域名；fnOS 在调用前校验 NAS 登录态。
- 文件位置：`app/ui/index.cgi`（打包工具会处理可执行权限）。
- 安全：拒绝 `..` 目录穿越；只从预期应用目录提供文件；缺失/非法文件返回明确状态码；**绝不把请求路径拼进 shell 命令执行**。

## 5. 应用依赖（install_dep_apps）

```ini
install_dep_apps=database:cache
```

- **顺序**：多个依赖**从右到左**安装启用（右边先就绪）。
- **版本**：`database>2.2.2` 声明最低版本；仅在依赖特定行为时才声明。
- **嵌套**：依赖检查**不递归**——即使依赖的依赖已声明，当前应用也要直接声明自己需要的全部依赖。
- 建议：只声明直接依赖；依赖名保持稳定；干净设备实测依赖链；缺失时写 `TRIM_TEMP_LOGFILE` 给出清晰错误。

## 6. 中间件服务（Redis / MinIO / RabbitMQ）

在 `manifest` 中 `install_dep_apps=redis` / `minio` / `rabbitmq` 声明，服务地址均为 `127.0.0.1` 标准端口（6379 / 9000 / 5672）。

- **Redis**：`redis.ConnectionPool(host="127.0.0.1", port=6379, db=1, decode_responses=True, max_connections=10)`。用独立 db 编号或 key 前缀，避免与其他应用冲突。
- **MinIO**：`Minio(endpoint="127.0.0.1:9000", access_key=..., secret_key=..., secure=False)`。**密钥不硬编码进包**，通过向导变量/环境变量注入。
- **RabbitMQ**：`pika.PlainCredentials` + `BlockingConnection(host="127.0.0.1", port=5672)`。使用应用专属的 queue / exchange / routing key。

通用建议：只声明实际需要的中间件；干净设备实测；服务不可用时给清晰用户可见错误；数据库/桶/队列/key 一律加应用命名空间。

## 7. 运行时环境（Python / Node.js / Java）

```ini
install_dep_apps=python312        # 或 nodejs_v22 / java-21-openjdk
```

生命周期脚本中调用运行时命令前，先把运行时 bin 加入 PATH：

```bash
export PATH=/var/apps/python312/target/bin:$PATH   # nodejs_v22 / java-21-openjdk 同理
```

Python 建议 venv 隔离应用自身依赖：`python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`。应用依赖保存在应用目录或专用虚拟环境中，不要污染系统环境。

## 8. 图标规范

**包图标**（应用包根目录，必备两个）：
- `ICON.PNG`：64×64 px；`ICON_256.PNG`：256×256 px。
- 要求：PNG/JPG、sRGB、**≤1024 KB**、完整正方形画布；视觉主体用**圆角矩形风格**（不要直角满铺方形），圆角/留白与系统图标一致；64px 下主体仍清晰可辨，重要内容不贴边。

**入口图标**：放 `app/ui/images/icon_64.png` + `icon_256.png`，config 里引用 `images/icon_{0}.png`，fnOS 自动替换 `{0}` 为所需尺寸。

**打包前检查清单**：根目录有 `ICON.PNG` + `ICON_256.PNG`；大小 ≤1024KB；64px 可辨；圆角矩形主体；`icon_{0}` 引用对应的两个尺寸文件都已放入 UI 目录。
