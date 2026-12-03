# 飞牛 fnOS 应用开发示例与代码模板

本文件提供可直接复用的实战示例：① 最小静态应用 HelloFnos 完整流程；② 通用 CGI 入口模板；③ 开放 API 后端调用模板；④ 前端授权/页面交互模板。

---

## 示例 1：最小静态应用 HelloFnos

目标：创建一个通过 `index.cgi` 访问的静态页面应用，无需应用端口。

### 1) 创建项目
```bash
fnpack create HelloFnos
```
关键文件：`manifest`、`config/privilege`、`app/www`（静态文件）、`app/ui/config`（桌面入口）、`app/ui/index.cgi`（CGI 入口）。

### 2) 添加静态页面 `app/www/index.html`
```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Hello fnOS</title>
  <style>
    body { min-height:100vh; display:grid; place-items:center; margin:0;
      font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
      background:#eef6ff; color:#1f2937; }
    main { text-align:center; }
    h1 { margin-bottom:12px; font-size:40px; }
  </style>
</head>
<body>
  <main>
    <h1>Hello fnOS</h1>
    <p>Hello fnOS 应用正在运行。</p>
  </main>
</body>
</html>
```

### 3) 配置 `manifest`
```ini
appname="HelloFnos"
version="1.0.0"
display_name="Hello fnOS"
desc="一个最小的飞牛 fnOS 应用。"
maintainer="Your Name"
maintainer_url="https://example.com"
source="thirdparty"
platform="all"
ctl_stop=false
```
> 无原生二进制用 `platform=all`；`ctl_stop=false` 隐藏启停控制（纯静态页无后台服务）。

### 4) 配置 `config/privilege`
```json
{
  "defaults": { "run-as": "package" },
  "username": "hellofnos",
  "groupname": "hellofnos"
}
```

### 5) 配置桌面入口 `app/ui/config`
```json
{
  ".url": {
    "HelloFnos.Application": {
      "title": "Hello fnOS",
      "icon": "images/icon_{0}.png",
      "type": "iframe",
      "url": "/cgi/ThirdParty/HelloFnos/index.cgi/",
      "allUsers": true
    }
  }
}
```
添加图标：`app/ui/images/icon_64.png`、`app/ui/images/icon_256.png`。CGI 入口不声明端口；服务类应用通常通过应用端口或统一网关暴露 UI。

### 6) 添加 CGI 入口 `app/ui/index.cgi`
```bash
#!/bin/bash
BASE_PATH="/var/apps/HelloFnos/target/www"
URI_NO_QUERY="${REQUEST_URI%%\?*}"
REL_PATH="/"
case "$URI_NO_QUERY" in
  *index.cgi*) REL_PATH="${URI_NO_QUERY#*index.cgi}" ;;
esac
[ -z "$REL_PATH" ] || [ "$REL_PATH" = "/" ] && REL_PATH="/index.html"
TARGET_FILE="${BASE_PATH}${REL_PATH}"
if echo "$TARGET_FILE" | grep -q '\.\.'; then
  echo "Status: 400 Bad Request"; echo "Content-Type: text/plain; charset=utf-8"; echo ""; echo "Bad Request"; exit 0
fi
[ ! -f "$TARGET_FILE" ] && { echo "Status: 404 Not Found"; echo "Content-Type: text/plain; charset=utf-8"; echo ""; echo "404 Not Found"; exit 0; }
case "${TARGET_FILE##*.}" in
  html|htm) mime="text/html; charset=utf-8" ;;
  css) mime="text/css; charset=utf-8" ;;
  js) mime="application/javascript; charset=utf-8" ;;
  png) mime="image/png" ;; jpg|jpeg) mime="image/jpeg" ;; svg) mime="image/svg+xml" ;;
  *) mime="application/octet-stream" ;;
esac
echo "Content-Type: $mime"; echo ""; cat "$TARGET_FILE"
```
> `BASE_PATH` 须与安装后路径一致（`/var/apps/HelloFnos/target/www`）。

### 7) 打包与安装
```bash
fnpack build                # 生成 .fpk
# 复制到测试设备后：
appcenter-cli install-fpk HelloFnos.fpk
# 若项目已在测试设备上：
cd /path/to/HelloFnos && appcenter-cli install-local
```

---

## 示例 2：通用 CGI 入口模板（复用要点）
- `BASE_PATH` 用环境变量更稳妥：`BASE_PATH="$TRIM_APPDEST/www"`。
- 必须过滤 `..` 防目录穿越（见上方 400 处理）。
- 不在 CGI 中做任何权限判断的目录遍历到未授权路径；展示路径用 `trim.file.convertPath` 转换。

---

## 示例 3：后端调用开放 API（Node.js 模板）
```js
const http = require('http');
const fs = require('fs');

function callTrimApi(req, data) {
  const token = process.env.TRIM_API_TOKEN;        // 每次从环境变量读取，勿持久化
  const body = JSON.stringify({ reqId: String(Date.now()), req, appName: 'your-app', data });
  return new Promise((resolve, reject) => {
    const reqOpt = {
      socketPath: '/var/run/trim_open_gateway_apiscope.socket',
      path: '/api/v1/trimapp', method: 'POST',
      headers: { 'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(body), Authorization: `Bearer ${token}` },
    };
    const r = http.request(reqOpt, (res) => {
      let raw = '';
      res.on('data', (c) => (raw += c));
      res.on('end', () => resolve(JSON.parse(raw)));
    });
    r.on('error', reject);
    r.write(body); r.end();
  });
}

// 查询当前用户已授权目录
callTrimApi('trim.file.getUserAccessibleFolders', { uid: 1000 })
  .then((r) => console.log(r.data.paths));
```

---

## 示例 4：前端授权与页面交互（JS SDK 模板）
```js
import { TrimApp, createAuthState } from '@trimjs/web-app';
const sdk = new TrimApp();

async function init() {
  const cfg = await sdk.getPlatformConfig();        // 读语言/主题/系统版本
  applyTheme(cfg.theme);
  if (sdk.isWeb && !sdk.isStandaloneWeb) {           // 仅 Web 宿主可监听
    await sdk.$on('os/theme', applyTheme);
    await sdk.$on('os/language', applyLanguage);
  }
}

async function requestUserDir() {
  if (sdk.isStandaloneWeb) {                          // 独立浏览器：走授权路由
    const state = createAuthState();
    await sdk.openAppAuth('pickUserFile', {
      appName: 'your-app', directory: true,
      redirectUri: '/app/your-app/callback.html', state,
    }, { target: '_blank', features: 'width=750,height=630' });
  } else {                                            // 宿主内：直接调用
    const res = await sdk.pickUserFile({ directory: true,
      sidebarGroup: ['myFiles', 'otherShare', 'favorites'] });
    if (res?.data?.length) useFolders(res.data);
  }
}
```

## 示例 5：统一网关型 Native 应用骨架（官方 Notepad 案例精要）

适用：常驻 Node 服务 + WebSocket + NAS 登录态。完整细节见 `references/advanced.md` 第 2 节。

**manifest 关键字段**（网关型不需要 `service_port`）：

```ini
appname=notepad
desktop_uidir=ui
desktop_applaunchname=notepad.main
install_dep_apps=nodejs_v22
os_min_version=1.1.3100    ; 使用统一网关时国内版必须声明
ctl_stop=true
```

**后端（Express）监听 Unix Socket 而非端口**：

```js
const SOCKET_PATH = process.env.SOCKET_PATH || "";
const GATEWAY_PREFIX = process.env.GATEWAY_PREFIX || "/app/notepad";

// 可信身份来自网关 Header，客户端传来的 uid 一律不信任；再清洗一次防注入
function getUserId(req) {
  return String(req.headers["x-trim-userid"] || "local").replace(/[^a-zA-Z0-9_-]/g, "_");
}

app.use("/", router);
app.use(GATEWAY_PREFIX, router);          // 网关前缀与根路径双挂载

if (SOCKET_PATH) {
  fs.rmSync(SOCKET_PATH, { force: true });
  app.listen(SOCKET_PATH, () => console.log(`running on ${SOCKET_PATH}`));
} else {
  app.listen(PORT, () => console.log(`http://localhost:${PORT}`));  // 本地开发分支
}
```

**cmd/main 启停脚本要点**（完整版见官方 Notepad 案例）：

```bash
export PATH=/var/apps/nodejs_v22/target/bin:$PATH     # 运行时注入 PATH
DATA_DIR="${TRIM_DATA_SHARE_PATHS%%:*}"               # 取第一个共享目录
SOCKET_PATH="${TRIM_APPDEST}/app.sock"                # Socket 必须落在 target 下
DATA_DIR="$DATA_DIR" GATEWAY_PREFIX="$GATEWAY_PREFIX" SOCKET_PATH="$SOCKET_PATH" \
  node server.js >> "$LOG_FILE" 2>&1 &
echo "$!" > "$PID_FILE"
# stop: 先 kill -TERM，轮询 10s 未退出再 kill -KILL；最后 rm -f "$SOCKET_PATH"
# status: PID 存活 exit 0，否则 exit 3
```

**app/ui/config**（网关入口，`protocol`/`port` 被忽略）：

```json
{ ".url": { "notepad.main": {
  "title": "Notepad", "icon": "images/icon_{0}.png", "type": "iframe",
  "protocol": "", "gatewayPrefix": "/app/notepad", "gatewaySocket": "app.sock",
  "url": "/app/notepad", "allUsers": true } } }
```

## 示例 6：Docker 应用要点（官方 hello-docker 案例精要）

- 创建：`fnpack create {appname} --template docker`；Compose 位于 `app/docker/docker-compose.yaml`。
- Compose 可直接用框架环境变量：

```yaml
services:
  web:
    image: nginx:alpine
    container_name: hello-docker-web
    restart: unless-stopped
    ports:
      - "${TRIM_SERVICE_PORT}:80"
    volumes:
      - "${TRIM_APPDEST}/docker/html:/usr/share/nginx/html:ro"
```

- `config/resource` 声明项目（`path` 相对 `app/` 目录）：

```json
{ "docker-project": { "projects": [ { "name": "hello-docker", "path": "docker" } ] } }
```

- `config/privilege` 保持默认 package（容器内进程身份不由 privilege 管理）。
- `cmd/main`：start/stop 通常交给 Docker 项目资源处理，`status` 必须准确判断——用最能代表应用可用性的容器：

```bash
is_running() { docker inspect "$CONTAINER_NAME" 2>/dev/null | grep -q '"Status": "running"'; }
```

- 多架构注意：包可声明 `platform=all`，但**镜像不支持目标架构时容器照样起不来**——x86 + ARM 都要确认镜像有对应架构。
- 入口 `port` 必须与 `manifest.service_port` 和 Compose 端口映射三方一致。
