# 飞牛 fnOS 开放 API（Open API）参考

本文件覆盖 fnOS 开放 API 的完整能力：调用方式（API Scope、JS SDK、后端 API、认证）、授权与文件（共享/用户授权、权限检查、路径转换）、页面路由、页面交互、平台配置、错误码。

**设计目标**：在应用体验与系统安全之间取得平衡——提升交互（应用内授权/打开系统页）、保持权限边界清晰（仍须用户/管理员明确授权，拿到路径也不绕过当前用户权限）、支持多用户（结合统一网关按 uid 区分内容）、复用系统页面、适配宿主界面状态。

**阅读顺序**：① 调用方式 → ② 授权与文件概览 → ③ 页面路由 → ④ 页面交互 / 平台配置 → ⑤ 错误码。

---

## 1. 调用方式（通用接入）

两类接口：
- **前端 JS SDK**（`@trimjs/web-app`）：应用页面内调用，用于打开授权页/文件管理器/应用设置、读取平台配置、监听主题与语言变化。
- **后端 API**：应用服务端调用，查询授权结果、检查文件权限、读取平台配置。

### 1.1 API Scope 声明（config/resource）
在 `config/resource` 中声明实际要用到的 Scope（只声明真正用到的，不要写满）：

```json
{
  "api-scope": [
    "trim.file.userAccess",
    "trim.file.userAcl"
  ]
}
```

| 能力 | Scope | 说明 |
|------|-------|------|
| 应用共享授权管理 | `trim.file.sharedAccess` | 管理员为应用授权目录，查询/删除授权目录 |
| 用户授权管理 | `trim.file.userAccess` | 当前用户选择并授权自己的目录/文件，查询/删除授权结果 |
| 文件权限检查 | `trim.file.userAcl` | 检查某用户对指定路径是否可读/写/删 |
| 路径转换 | `trim.file.path` | `/vol1/...` 内部路径转用户可理解的语义路径 |
| 平台配置读取 | `trim.system.getPlatformConfig` | 后端读取系统语言与版本 |

> 声明 Scope 只是接入前提；实际可访问的目录/文件仍取决于用户授权、管理员设置和 token 校验。

### 1.2 前端 JS SDK
**前置**：调用 JS SDK 必须在 `manifest` 声明 `micro_app=true`，否则页面不按微应用环境加载，SDK 能力无法初始化。
```ini
# manifest
micro_app=true
```
SDK 包：`https://www.npmjs.com/package/@trimjs/web-app`
```bash
npm install @trimjs/web-app
```
```js
import { TrimApp } from '@trimjs/web-app';
const sdk = new TrimApp();
const config = await sdk.getPlatformConfig();
```

**区分运行环境**（调用前判断）：
- `sdk.isWeb`（boolean）：当前运行时是否为 Web 环境（移动端 App 内嵌通常为 `false`）。
- `sdk.isStandaloneWeb`（boolean）：当前页面是否独立浏览器页面（`true` 表示未运行在宿主环境中）。

文件选择与授权能力按 `isStandaloneWeb` 选择入口：
- `isStandaloneWeb === false`：直接调用 `pickSharedFile` / `pickUserFile` 等。
- `isStandaloneWeb === true`：调用 `openAppAuth` 打开授权页，通过 `redirectUri` 接收结果（建议结合统一网关，保证同域，`postMessage` 同源校验）。

**监听变化限制**：`$on` 仅支持 Web 宿主环境（`isWeb === true && isStandaloneWeb === false`）；移动端内嵌页与独立浏览器页不支持。

**处理授权回调**（独立浏览器场景）：
```js
// 原页面：用户点击触发
import { TrimApp, createAuthState } from '@trimjs/web-app';
const sdk = new TrimApp();
const authState = createAuthState();
if (sdk.isStandaloneWeb) {
  await sdk.openAppAuth('pickUserFile', {
    appName: 'your-app',
    directory: true,
    redirectUri: '/app/your-app/callback.html',
    state: authState,
  }, { target: '_blank', features: 'width=750,height=630' });
}

// 回调页 callback.html
const sdk2 = new TrimApp();
const result = sdk2.parseAppAuthCallback(window.location.href);
// 校验 result.state 确认来自本次请求
if (window.opener && !window.opener.closed) {
  window.opener.postMessage({ type: 'your-app:auth-result', result }, window.location.origin);
}
window.close();

// 原页面监听
window.addEventListener('message', (event) => {
  if (event.origin !== window.location.origin) return;
  if (event.data?.type !== 'your-app:auth-result') return;
  refreshAccessiblePaths();
});
```
> 提示：建议保留「刷新授权状态」按钮；移动端部分浏览器 `_blank` 行为不稳定，`window.opener` 可能不存在。也可用 `target: '_self'` 让回调链路更稳定（但会跳转原页面）。`openAppAuth` 必须由用户点击触发，否则浏览器可能拦截。

### 1.3 后端 API
统一端点（仅应用服务端通过 Unix Socket 调用，切勿前端直调或暴露 token）：
```http
POST /api/v1/trimapp
Unix Socket: /var/run/trim_open_gateway_apiscope.socket
Content-Type: application/json
Authorization: Bearer <token>
```
```bash
curl --unix-socket /var/run/trim_open_gateway_apiscope.socket \
  -X POST http://localhost/api/v1/trimapp \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <token>' \
  -d '{"reqId":"1","req":"trim.system.getPlatformConfig","appName":"your-app","data":{}}'
```

**请求结构**：
```json
{ "reqId": "string", "req": "trim.system.getPlatformConfig", "appName": "string", "data": {} }
```
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `reqId` | string | 否 | 请求 ID，响应原样返回 |
| `req` | string | 是 | 后端能力标识 |
| `appName` | string | 是 | 应用名 |
| `data` | object | 否 | 具体接口参数 |

**响应结构**：
```json
{ "reqId": "string", "code": 0, "msg": "", "data": {} }
```
`code` 为 `0` 表示成功；非 `0` 失败。

**认证**：所有后端 API 需有效 token。`TRIM_API_TOKEN` 由系统在调用应用脚本（如 `cmd/main`）时注入环境变量，应用无需自己申请。每次调用从 `process.env.TRIM_API_TOKEN` 读取并放入 `Authorization: Bearer <token>`。**不要持久化到数据库/文件/配置，也不要写进前端代码或静态文件**（token 可能在重注册/重装/环境变化后更新）。
```js
const token = process.env.TRIM_API_TOKEN;
await request({
  socketPath: '/var/run/trim_open_gateway_apiscope.socket',
  path: '/api/v1/trimapp',
  method: 'POST',
  headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
  body: { reqId: String(Date.now()), req: 'trim.system.getPlatformConfig', appName: 'your-app', data: {} },
});
```

---

## 2. 授权与文件（Authorization）

**核心约束**：应用服务以独立应用用户运行（非当前登录用户），访问用户存储前系统须把对应路径 ACL 授予该应用用户。没有接入授权接口时，应用只能引导用户进应用设置手动添加授权目录；接入后可在自己页面内直接打开选择框并拿结果。

- 选择器调用**直接返回本次授权结果**；后端查询授权结果主要用于页面刷新、服务重启后同步、后端业务读取已有授权路径。
- 拿到授权路径 + 应用用户 ACL，**不代表可绕过当前使用用户的系统权限**；返回内容前仍应按当前用户 `uid` 检查权限。

### 2.1 选择授权方式
- 不按使用用户区分内容 → 应用共享授权（`trim.file.sharedAccess`）。
- 按使用用户提供不同内容 → 用户个人授权（`trim.file.userAccess`，建议结合统一网关用当前用户 `uid` 查询）。

### 2.2 应用共享授权（管理员操作，仅目录）
Scope：`trim.file.sharedAccess`。普通用户调用会失败（直调 `code:1`/`msg:"仅管理员可进行此操作"`；路由回调 `status:"error"`/`error:"access_denied"`）。**只支持目录授权**。

**前端**：
- `pickSharedFile(params?)` 打开目录选择器，让管理员选择授权目录。
```ts
pickSharedFile(params?: SharedFilePickerParams): Promise<AppBridgeResponse<string[]> | undefined>
```
```js
const result = await sdk.pickSharedFile({ title:'选择授权目录', okText:'确认授权',
  sidebarGroup:['myFiles','otherShare','favorites'] });
if (result?.data?.length) await refreshSharedAccessibleFolders();
```
- `authorizeSharedFile(path)` 对已知目录重新申请授权：
```ts
authorizeSharedFile(path: string): Promise<AppBridgeResponse<string[]> | undefined>
```

**后端**：
- 查询授权目录：`trim.file.getSharedAccessibleFolders`（无 data 参数）
```json
{ "req":"trim.file.getSharedAccessibleFolders", "appName":"your-app", "data":{} }
// 响应 data: { "paths": ["/vol1/1000/data"] }
```
- 删除授权目录：`trim.file.delSharedAccessibleFolder`
```json
{ "req":"trim.file.delSharedAccessibleFolder", "appName":"your-app",
  "data": { "path": "/vol1/1000/data" } }
// 响应 data: { "suc": true }
```

### 2.3 用户个人授权（当前用户，目录或文件）
Scope：`trim.file.userAccess`。建议结合统一网关识别当前用户 `uid`，再用该 `uid` 查询/管理目录授权路径；文件授权结果以选择器返回路径为准。

**前端 `pickUserFile(params?)`**：
```ts
pickUserFile(params?: FilePickerParams): Promise<AppBridgeResponse<string[]> | undefined>
```
- 申请**目录**授权：`directory: true`（只支持单选，即使传 `multiple` 也按单目录处理）。
- 申请**文件**授权：`directory: false`；可用 `accept` 限制扩展名。`data` 为授权文件路径。
```js
const r1 = await sdk.pickUserFile({ directory:true, title:'选择授权目录',
  sidebarGroup:['myFiles','otherShare','favorites'] });
const r2 = await sdk.pickUserFile({ directory:false, accept:['.jpeg','.png'],
  sidebarGroup:['myFiles'] });
```
- `authorizeUserFile(path)` 对已知路径重新申请授权（文件直接用返回路径；目录后续可用查询接口同步列表）。

**后端**：
- 查询当前用户已授权目录：`trim.file.getUserAccessibleFolders`（只返回目录，不含文件授权）
```json
{ "req":"trim.file.getUserAccessibleFolders", "appName":"your-app",
  "data": { "uid": 1000 } }
// 响应 data: { "paths": ["/vol1/home/user"] }
```
- 删除用户授权目录：`trim.file.delUserAccessibleFolder`
```json
{ "req":"trim.file.delUserAccessibleFolder", "appName":"your-app",
  "data": { "uid": 1000, "path": "/vol1/home/user" } }
// 响应 data: { "suc": true }
```

### 2.4 文件权限检查（trim.file.userAcl）
Scope：`trim.file.userAcl`。用于判断**当前使用用户**能否访问某路径（不用于授权应用）。返回列表/预览/写入/删除前，按当前用户 `uid` 检查权限；写入或删除时再查 `writable`/`deletable`。
```json
{ "req":"trim.file.checkUserACL", "appName":"your-app",
  "data": { "uid": 1000, "path": ["/vol1/1000/data/test.txt","/vol1/1000/data/demo"] } }
```
`path` 可单值或数组。响应：
```json
{ "code":0, "data": [ { "path":"/vol1/1000/data/test.txt",
  "readable":true, "writable":false, "deletable":false } ] }
```
路径不存在或应用无权读取状态时，`readable/writable/deletable` 均为 `false`。

### 2.5 路径转换（trim.file.path）
Scope：`trim.file.path`。把 `/vol1/...` 内部路径转成用户易理解的语义路径（如 `存储空间1/admin 的文件/photo`）。
```json
{ "req":"trim.file.convertPath", "appName":"your-app",
  "data": { "path": ["/vol1/1000/photo","/vol1/1000/demo.pdf"], "language":"zh-CN" } }
```
- `path`：单值或数组。`language`（必填）：展示语言（如 `zh-CN`、`en-US`），按当前界面语言传。
- 响应 `data.result[].semanticPath` 为转换后路径；`status` 为 `0` 表示成功。

### 2.6 JS SDK 类型定义
```ts
interface SharedFilePickerParams {
  title?: string; okText?: string;
  sidebarGroup?: SidebarGroup[]; creatable?: boolean; disabledPaths?: string[];
}
interface FilePickerParams {
  multiple?: boolean; directory?: boolean; accept?: string[];
  sidebarGroup?: SidebarGroup[]; title?: string; okText?: string;
  creatable?: boolean; disabledPaths?: string[];
}
type SidebarGroup = 'myFiles'|'otherShare'|'external'|'remote'|'favorites'|'team';
interface AppBridgeResponse<T> { code: number; msg: string; data: T; }
```
`SidebarGroup` 含义：myFiles 我的文件 / otherShare 他人共享 / external 外接存储 / remote 远程挂载 / favorites 我的收藏 / team 团队空间。

---

## 3. 页面路由（前端 JS SDK，无 Scope）

打开宿主系统页或外部地址。打开文件/文件管理器/文件详情前，应确保目标路径来自授权范围并按需检查当前用户权限（页面路由只负责打开，不替应用完成授权/权限判断）。

| 方法 | 说明 | 最低系统/App 版本 |
|------|------|------|
| `openFile(path)` | 宿主打开指定文件 | 1.2.0401 / 1.34.0 |
| `showFileDetails(paths[], options?)` | 打开文件详情页（可查看元数据/调整权限） | 1.2.0401 / 1.34.0 |
| `openFileManager(path)` | 打开文件管理器并定位路径 | 1.2.0401 / 1.34.0 |
| `openAppSetting()` | 打开当前应用设置页 | 1.2.0401 / 1.34.0 |
| `openURL(url, target?, features?)` | 打开外部地址（Web 遵循 `window.open`；移动 WebView 用系统浏览器） | 1.2.0401 / 1.34.0 |

```js
await sdk.openFile('/vol1/1000/demo.pdf');
await sdk.showFileDetails(['/vol1/1000/photos/1.jpg']);
await sdk.openFileManager('/vol1/1000');
await sdk.openAppSetting();
await sdk.openURL('https://example.com', '_blank');
```
> `openURL` 不同宿主表现不同，需保持返回路径或刷新状态时，应用应自行设计回到原页面的逻辑。

---

## 4. 页面交互（前端 JS SDK，无 Scope）

更新标题、设置离开提示、关闭页面，并跟随宿主语言/主题变化。初始化时读语言/主题/系统版本（见平台配置）；`$on` 仅支持 Web 宿主环境。

| 方法 | 说明 |
|------|------|
| `setTitle(title)` | 设置窗口标题 |
| `$on('os/theme', cb)` | 监听主题变化，回调 `(theme:'dark'|'light')=>void` |
| `$on('os/language', cb)` | 监听语言变化，回调 `(language:string)=>void` |
| `setExitPageTips(params?)` | 设置离开确认提示；传空调用清除 |
| `close()` | 关闭当前应用页面 |

```js
const config = await sdk.getPlatformConfig();
applyTheme(config.theme);
if (sdk.isWeb === true && sdk.isStandaloneWeb === false) {
  await sdk.$on('os/theme', (theme) => { document.documentElement.dataset.theme = theme; });
  await sdk.$on('os/language', (lang) => { document.documentElement.lang = lang; });
}
await sdk.setTitle('任务详情');
await sdk.setExitPageTips({ title:'Leave?', content:'Unsaved changes may be lost.' });
// 保存完成后清除：
await sdk.setExitPageTips();
await sdk.close();
```
> 移动端 App 内嵌页与独立浏览器页不要展示依赖 `$on` 的功能入口。

---

## 5. 平台配置（Platform Config）

读取宿主语言、主题、系统版本、格式配置，用于初始化文案、适配暗黑/浅色、后端按系统语言/版本返回不同内容。

- **前端**：初始化优先用 `getPlatformConfig()`（无 Scope）。返回 `PlatformConfig`：`theme`('dark'|'light')、`language`、`systemLanguage?`、`appVersion?`、`systemVersion`、`format.date?`、`format.time?`。
- **后端**：`trim.system.getPlatformConfig`（需声明同名 Scope）。只返回 `systemLanguage` 与 `systemVersion`。
```json
// 前端返回示例
{ "theme":"light", "language":"zh-CN", "systemLanguage":"zh-CN",
  "systemVersion":"1.2.0301", "format": { "date":"YYYY-MM-DD", "time":"24h" } }
// 后端请求
{ "req":"trim.system.getPlatformConfig", "appName":"your-app", "data":{} }
// 后端响应 data: { "systemLanguage":"zh-CN", "systemVersion":"1.2.0401" }
```

---

## 6. 错误码

两类错误码：`code` 为 `0` 成功，非 `0` 失败。

### 6.1 JSSDK 错误码
| code | 含义 | 处理建议 |
|------|------|----------|
| `0` | 成功 | 不处理 |
| `1000000` | 服务或内部异常 | 刷新状态后再试 |
| `1000001` | 登录或认证失败 | 重新登录/认证 |
| `1000002` | 管理员权限或 API Scope 不足 | 检查 Scope 声明 |
| `1000030` | 请求不合法或路径不支持该操作 | 检查参数、路径类型、能力状态 |
| `1000300` | 未找到已安装应用 | 确认应用已安装且运行 |
| `1000701` | 路径不存在 | 提示用户重选存在的路径 |
| `1003103` | 应用权限校验失败 | 尝试重新安装应用 |
| `1003201` | 管理员已关闭该应用的普通用户授权 | 提示仅管理员可操作 |

> 普通用户调用应用共享授权入口：宿主内直调可能返回 `code:1`/`msg:"仅管理员可进行此操作"`；路由回调可能返回 `status:"error"`/`error:"access_denied"`。

### 6.2 API 错误码（后端）
优先看 HTTP 状态码、`code`、`msg`。
| HTTP | code | msg | 处理建议 |
|------|------|-----|----------|
| 200/400 | `200001` | Invalid Params | 检查 JSON 格式、字段类型 |
| 401 | `200004` | Unauthorized | 检查是否拿到有效 token |
| 403 | `200003` | Forbidden | 检查是否声明对应 Scope，token 是否含该 Scope |
| 404 | `200005` | Not Found | 检查 `req` 是否写错、接口是否已注册、系统版本是否提供 |
| 200/500 | `200006` | Internal Error | 业务模块内部错误 |
