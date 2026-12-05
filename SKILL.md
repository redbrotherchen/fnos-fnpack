---
name: fnos-fnpack
version: "1.6.0"
display_name: "飞牛 fnOS 应用打包与审查"
display_name_en: "fnOS FPK Packaging & Review"
description: |
  把项目打包成可安装的飞牛 fnOS .fpk 应用包：提供静态/CGI 起手模板、fnpack 构建/签名、结构预检与设备安装验证指引，并从工程审查视角检查入口、权限、开放 API、Token、文件授权与路径安全；含 2026-12-03 重抓的 39 篇官方 Markdown 文档快照与工程模板。触发：打包飞牛 app、做 fpk、fnpack、飞牛应用开发、打包 fnOS 应用、安装 fpk 到飞牛、给 fpk 解包改名/重新签名、从 docker 镜像提取应用、审查 fnOS 应用。
description_zh: |
  面向飞牛 fnOS 的 .fpk 打包、签名、验证与安全审查技能：从模板生成、fnpack 构建/签名、预检到设备安装，兼顾 manifest、权限、开放 API、文件访问边界与已有包解包改造。
description_en: |
  Package, sign, verify, and review fnOS .fpk apps: starter template, fnpack build/sign, preflight checks, device install guidance, API token safety, file-access boundaries, and reworking existing .fpk packages.
agent_created: true
metadata:
  tags: [fnos, 飞牛, fnpack, fpk, 应用打包, 安全审查, nas]
  category: development
  binary_download: "https://developer.fnnas.com/docs/cli/fnpack/"
  notes: "通用技能包：路径用 $SKILL_DIR 表示技能目录；fnpack 需在 PATH 或用 FNPACK_BIN 指定；设备侧用已授权的 fnOS CLI（下文记作 $CLI）。"
---

# 飞牛 fnOS 应用打包（fnos-fnpack）

> **环境约定**：下文 `$SKILL_DIR` 指本技能所在目录。`fnpack` 需可在 PATH 中调用，或用环境变量 `FNPACK_BIN` 指向二进制；可选包装器 `$SKILL_DIR/scripts/fnpack` 支持 `FNPACK_BIN` / `FNPACK_CONFIG_HOME` 自定义（适用于 `~/.config` 只读、证书需放别处的环境）。正式包需先导入开发者证书后 `fnpack build` 签名，`--nosign` 仅用于本地自测；设备侧用你已授权的 fnOS CLI（下文记作 `$CLI`）。不同环境的 fnpack 版本、证书位置、CLI 路径各不相同，实际参数以本机 `fnpack --help` / `$CLI --help` 为准，不要照抄示例。


把代码打包成可安装到飞牛 fnOS 的 `.fpk` 应用包，并对入口、权限、开放 API 与文件访问做基本审查。知识来源：飞牛应用开放平台官方文档 <https://developer.fnnas.com/docs/guide/>，以及社区开源技能的工程原则与安全审查要点（已提炼整合）。

下文 `$SKILL_DIR` 指本技能目录（即 `SKILL.md` 所在目录），`fnpack` 指本机可用的打包命令；示例中的路径均为占位符，使用时按实际环境替换。

## 1. 准备与基本原则

- **先分类**：静态 CGI、独立端口、统一网关或 Docker。静态页优先 `index.cgi`；有 WebSocket、常驻服务或需要复用 NAS 登录态时用统一网关；多服务编排才考虑 Docker。
- **fnpack**：从官方下载页 <https://developer.fnnas.com/docs/cli/fnpack/> 安装对应平台二进制并加入 `PATH`。不同版本的子命令和参数可能不同，动手前用 `fnpack --help` 确认；不要照抄其他环境的参数。
- **签名**：正式分发包需要开发者证书（`fnpack cert import ...` 后正常 `fnpack build`）；`--nosign` 仅用于本地自测，不可当作可上架包。
- **证书准备**：正式分发包需开发者证书。先 `fnpack cert import -key <私钥> -crt <证书>` 导入，再用 `fnpack cert status` 确认 ready。若 `~/.config` 只读，可用 `XDG_CONFIG_HOME` 指向可写目录（包装器支持 `FNPACK_CONFIG_HOME`）。证书过期或换机器后需重新导入。
- **安全审查脚本**：`scripts/validate_fnos_security.py`（本地已有，与 fnos-developer 的 `validate_fnos_project.py` 同源；本地版更贴近实测：允许 wizard 缺失、appname 占位符不误报）。
- **架构**：`platform=x86|arm|all`。`all` 只适用于不含架构相关二进制或镜像的包；有原生二进制或 Docker 镜像时必须确认目标设备架构。
- **路径**：脚本中一律使用 `TRIM_APPDEST` / `TRIM_PKGETC` / `TRIM_PKGVAR` / `TRIM_SERVICE_PORT` 等环境变量，不硬编码安装路径。
- **最小权限**：`config/privilege` 默认 `run-as=package`；`api-scope`、`join-groups`、`config/resource` 只声明实际用到的项；root 只用于必需的特权准备，长期服务进程应降权运行。
- **身份与文件**：网关登录态不等于业务授权；用户身份只信 `X-Trim-*`，授权目录不等于所有登录用户可访问，路径一律视为不可信输入。
- **Token**：只在后端内存读取 `TRIM_API_TOKEN`，不持久化、不打印、不下发前端。
- **验证边界**：预检和启发式审查都不替代 `fnpack build` 与真机测试。
- **设备端安装**：优先使用已授权的设备管理 CLI（下例记为 `$CLI`）调用应用中心接口；`appcenter-cli` 需要设备上的 trimrpc socket 权限，普通开发机会话通常不可用。

## 2. 快速流程

```bash
SKILL_DIR="<本技能目录>"

# 1) 纯静态页 / index.cgi 应用：用自带模板生成，避免 native 模板的空壳后端
python3 "$SKILL_DIR/scripts/make_static_cgi_app.py" HelloFnos ./HelloFnos --display-name "Hello 飞牛"

# 2) 编辑 manifest、config/*、app/ui/*、cmd/main、图标等业务内容

# 3) 结构预检（只读，build 前先跑）
python3 "$SKILL_DIR/scripts/check_fpk_project.py" ./HelloFnos

# 3b) 涉及开放 API / 网关 / 文件授权时追加安全审查
python3 "$SKILL_DIR/scripts/validate_fnos_security.py" ./HelloFnos

# 4) 打包
(cd HelloFnos && fnpack build)              # 正式包（需证书）
(cd HelloFnos && fnpack build --nosign)     # 仅自测，若当前版本支持
```

普通应用（有后端）用 `fnpack create myapp`；无桌面入口的服务用 `fnpack create myapp --without-ui`；Docker Compose 应用用 `fnpack create myapp --template docker`。

要提交上架时再补一步签名（`fnpack` ≥ 1.3.3 才支持 `cert` 与签名构建）：

```bash
openssl version && fnpack cert --help      # 先确认工具支持签名
openssl req -new -newkey rsa:2048 -nodes -keyout developer.key -out developer.csr
# 用 CSR 在开发者中心换发证书，拿到 developer.crt 后导入
fnpack cert import -crt ./developer.crt    # 私钥变了就连同 -key 一起导入
(cd HelloFnos && fnpack build)             # 已导入证书时 build 即签名包
```

本地自测用 `--nosign` 打包时，系统手动安装会提示「未经验证应用」；提交审核必须用有效证书签名的包。细节见 `references/quick-started__app-signing.md`。

## 3. 包目录结构

```text
myapp/
├── manifest                 # 必需，无扩展名，key=value
├── ICON.PNG                 # 64x64 包图标
├── ICON_256.PNG             # 256x256 包图标
├── config/
│   ├── privilege            # JSON：运行身份
│   └── resource             # JSON：共享目录 / Docker 项目 / 系统链接
├── cmd/
│   ├── main                 # start|stop|status
│   ├── install_init / install_callback
│   ├── upgrade_init / upgrade_callback
│   ├── uninstall_init / uninstall_callback
│   └── config_init / config_callback
├── wizard/                  # 可选：install/upgrade/uninstall/config 表单
└── app/
    ├── ui/
    │   ├── config           # JSON：入口定义
    │   └── images/          # icon_64.png / icon_256.png
    ├── www/                 # 静态页面
    └── docker/docker-compose.yaml
```

安装后目录在 `/var/apps/{appname}`；`target` 指向应用存储卷，`etc` / `var` / `tmp` / `home` 分别映射到配置、持久数据、临时目录和应用主目录。脚本中始终用环境变量定位，不要写死 `/vol...` 路径。

## 4. manifest 速查

- 基础：`appname`（唯一 ID，升级中保持稳定）、`version`、`display_name`、`desc`、`source=thirdparty`
- 平台：`platform=x86|arm|all`
- 兼容：`os_min_version` / `os_max_version`，按实测填写
- 运行：`ctl_stop`、`service_port`、`checkport`
- 安装：`install_type`、`install_dep_apps`（`:` 分隔，从右到左安装；嵌套依赖不递归解析）
- 桌面：`desktop_uidir`、`desktop_applaunchname`；使用 `@trimjs/web-app` 时加 `micro_app=true`
- 授权：`disable_authorization_path=true` 仅在完全不需要用户授权目录时使用
- 其他：`maintainer`、`maintainer_url`、`distributor`、`distributor_url`、`changelog`

最小静态应用示例：

```ini
appname=HelloFnos
version=1.0.0
display_name=Hello fnOS
desc=一个最小的飞牛 fnOS 应用。
source=thirdparty
platform=all
maintainer=Example Team
ctl_stop=false
checkport=false
```

## 5. 入口选择（三选一）

| 方式 | 适用场景 | 配置要点 |
| --- | --- | --- |
| 端口服务 | 独立服务、不依赖 NAS 登录态 | `type=iframe/url` + `protocol` + `port` + `url`，端口与 `service_port`、compose 映射一致 |
| index.cgi | 简单静态页、轻量包；不支持 WebSocket | `url=/cgi/ThirdParty/{appname}/index.cgi/`，入口文件在 `app/ui/index.cgi`，会校验 NAS 登录态 |
| 统一网关 | 常驻服务、WebSocket、复用系统域名与登录态 | `gatewayPrefix=/app/{appname}` + `gatewaySocket=app.sock`（放 `${TRIM_APPDEST}`），服务监听该 Unix Socket，读取 `X-Trim-*` 请求头 |

入口 ID 必须以 appname 为前缀（如 `myapp.main`）；多入口时用 `desktop_applaunchname` 指定桌面卡片打开的入口。文件打开方式用 `fileTypes` + `noDisplay=true`，路径经 `?path=` 传入时视为不可信输入。统一网关的 `gatewaySocket` 只填文件名，Socket 放 `TRIM_APPDEST`，启动前清理陈旧 Socket；身份只取 `X-Trim-*` 请求头。管理员入口通常 `allUsers=false` 且 `control.accessPerm=readonly`。

## 6. 权限与资源

`config/privilege` 示例：

```json
{"defaults":{"run-as":"package"},"username":"myapp_user","groupname":"myapp_group","join-groups":["video","render"]}
```

- `join-groups` 仅在访问 video / render 等系统组资源时添加。
- 用户文件访问依赖用户在设置中授权，或 `config/resource` 声明共享目录。
- `api-scope` 只声明实际调用的 Scope；不要用“全开”省事。

开放 API 只在服务端调用 `/api/v1/trimapp`，经 Unix Socket 与 `TRIM_API_TOKEN` 鉴权；前端不得直连，Token 不持久化、不打印、不下发前端，后端对允许的 `req` 做白名单。

`config/resource` 只声明实际用到的能力：

- **共享目录**：`data-share.shares[].name` 建议带应用前缀；运行时用 `TRIM_DATA_SHARE_PATHS` 或 `/var/apps/<appname>/share/...`。
- **系统链接**：`usr-local-linker.bin/lib/etc` 映射到 `/usr/local/`，命令名带应用标识避免冲突。
- **Docker 项目**：`docker-project.projects[].name + path`（相对 `app/`）；compose 可用 `${TRIM_SERVICE_PORT}` 等变量，镜像也必须支持目标架构。

## 7. 开放 API、文件授权与路径安全

- **用户身份**：统一网关只信 `X-Trim-Userid` / `X-Trim-Isadmin` / `X-Trim-Username`；请求体、查询参数、Cookie、自定义 Header 和 WebSocket 消息里的 UID / 管理员标记都不可信。
- **文件授权**：`trim.file.sharedAccess` 用于管理员共享目录，且仅支持目录、目录授权为单选；`trim.file.userAccess` 用于每个用户自己的目录/文件；文件授权结果不会进入 `getUserAccessibleFolders` 列表，授权目录也不等于所有登录用户可访问。
- **ACL**：返回列表/预览/下载前查 `readable`，写入前查 `writable`，删除前查 `deletable`；检查失败、路径不存在或 ACL 为 false 时默认拒绝。
- **路径展示**：调用 `trim.file.convertPath` 生成语义路径，必须传当前界面 `language`，不在页面上暴露内部存储路径。
- **路径边界**：用真实路径解析确认目标位于授权根目录内，并检查父目录；只判断字符串里有没有 `..` 不够，符号链接也要处理。
- **命令安全**：不把用户路径拼进 shell；必须调用外部程序时使用参数数组。
- **前端授权**：若使用 JS SDK，独立浏览器场景由用户点击触发授权，校验 `state` 与 `postMessage` 的 `origin`，回调 URL 不放敏感数据。
- **Scope 声明**：调用开放能力前要在包内声明对应 Scope（如 `trim.file.sharedAccess`、`trim.file.userAccess`），系统据此判断能否申请/调用；前后端调用规则、认证头与错误码见 `references/api__calling.md`、`references/api__error-codes.md`。
- 逐功能细节：`references/api__authorization__*.md`（共享/个人授权、ACL、路径转换）、`references/api__page__*.md`（打开页面与宿主交互）、`references/api__platform-config.md`（语言/主题/系统版本）。

## 8. 生命周期脚本

- 用 `fnpack create <appname>` 创建原生项目时不要加 `--template`；Docker 项目才加 `--template docker`。创建后不要删除模板自带文件或目录，只修改或新增。
- `cmd/main` 处理 `start|stop|status`；`status` 退出码 `0=运行中`、`3=未运行`，其他失败为 `1`。非守护进程可用模板 PID 文件让框架周期探测；自带守护进程时改测自身 status 或实际 PID；`stop` 要优雅停止并清理 PID / Socket。
- `install_callback` 阶段才生成框架环境变量目录；涉及安装目录、环境变量和安装后初始化的逻辑放在该阶段。
- 脚本要可重复执行；常规输出优先 stdout / stderr，失败前把简短、可执行的错误写入 `TRIM_TEMP_LOGFILE`，不要自建长期日志文件。
- 升级先验证或备份可回滚数据，迁移幂等；卸载尊重保留/删除选择，只删应用自建目录，绝不 `rm -rf` 框架目录。
- 清理范围严格限于应用自己创建的目录；`TRIM_APPDEST`、`TRIM_PKGETC`、`TRIM_PKGVAR`、`TRIM_PKGHOME`、`TRIM_PKGMETA`、`TRIM_PKGTMP` 等由框架创建、迁移和回收，不要直接删除。
- Docker 应用的启停由系统处理，`main` 的 `status` 可用 `docker inspect` 判断容器状态，容器名需与 compose 一致。

## 9. 依赖、中间件与运行时

- `install_dep_apps` 只声明直接依赖；多个依赖从右到左就绪；版本约束如 `database>2.2.2` 只在确实需要特定行为时写。依赖检查不递归，自己用到的都要直接声明。
- 中间件可用 `redis` / `minio` / `rabbitmq` 等依赖名，常见本机端口为 6379 / 9000 / 5672；数据库、桶、队列、key 一律加应用命名空间，密钥通过向导或环境变量注入，不硬编码进包。
- 运行时如 `python312` / `nodejs_v22` / `java-21-openjdk` 以依赖形式声明；调用前把对应 `/var/apps/<runtime>/target/bin` 加入 `PATH`；Python 用 venv 隔离应用依赖，不污染系统环境。
- 外部服务不可用、配置错误或资源不足时给出清晰的用户可见错误，不要静默失败。

## 10. 常用环境变量

- 路径：`TRIM_APPDEST`、`TRIM_PKGETC`、`TRIM_PKGVAR`、`TRIM_PKGTMP`、`TRIM_PKGHOME`
- 应用：`TRIM_APPNAME`、`TRIM_APPVER`、`TRIM_OLD_APPVER`、`TRIM_APP_STATUS`
- 用户：`TRIM_USERNAME`、`TRIM_GROUPNAME`、`TRIM_UID` / `TRIM_GID`
- 网络与数据：`TRIM_SERVICE_PORT`、`TRIM_DATA_SHARE_PATHS`、`TRIM_DATA_ACCESSIBLE_PATHS`、`TRIM_API_TOKEN`
- 系统：`TRIM_SYS_VERSION*`、`TRIM_SYS_ARCH`、`TRIM_SYS_LANGUAGE`
- 日志与元数据：`TRIM_TEMP_LOGFILE`、`TRIM_TEMP_UPGRADE_FOLDER`、`TRIM_PKGMETA`
- 向导字段直接以字段名作为环境变量；自定义字段用 `wizard_` 前缀，不要用 `TRIM_` 前缀。

## 11. 图标

- 根目录 `ICON.PNG`（64×64）与 `ICON_256.PNG`（256×256）：PNG/JPG、sRGB、≤1024KB、正方形、圆角矩形主体，两个尺寸视觉一致且 64px 下清晰。
- 入口图标放 `app/ui/images/icon_64.png` / `icon_256.png`，在入口配置中用 `icon=images/icon_{0}.png` 引用。
- 模板中的图标是占位图，上架前必须替换。

## 12. 静态/CGI 起手模板

`$SKILL_DIR/scripts/make_static_cgi_app.py <AppName> <目标目录> [--display-name 名称] [--maintainer 名称]` 会从 `$SKILL_DIR/templates/static-cgi.zip` 解压并生成一套可直接构建的静态/CGI 应用，包括：

- `manifest`：`platform=all`、`ctl_stop=false`、`checkport=false`
- `app/ui/config`：`type=iframe`，`url=/cgi/ThirdParty/<AppName>/index.cgi/`
- `app/ui/index.cgi`：轻量静态文件服务器，用脚本自身位置反推 `../www`，带基于 `realpath` 的路径边界防护和基础 MIME
- `app/www/index.html`：自检页面
- `cmd/main`：start/stop/status 骨架，纯静态页可将启动命令留空
- 两套图标、`config/privilege`、`config/resource`

脚本会自动替换占位符并给 `cmd/*` 与 `index.cgi` 加可执行位。目标目录必须不存在或为空；已存在的非空目录会被拒绝，不会覆盖。

## 13. 安装到设备并验证

以已授权的设备管理 CLI（下例记为 `$CLI`）为例：

```bash
$CLI storage overview                                      # 确认目标卷的 storId
$CLI app install-fpk /abs/path/myapp.fpk --volume-id <storId> --dry-run --yes
$CLI app install-fpk /abs/path/myapp.fpk --volume-id <storId> --yes
$CLI app list | grep -A8 myapp
$CLI app status myapp
```

- `--dry-run` 会上传并解析 fpk，是校验包合法性的第一道关。
- 安装是异步任务，返回任务 ID 后等待数秒再查状态，不要重复安装。
- `ctl_stop=false` 的静态/CGI 应用没有启停语义，对其执行 `app start` 返回 `code:10332` 是预期行为。
- 桌面图标和入口记录由用户桌面布局决定，新装应用不一定立即出现；判断安装成功以 `app list` / `app status` 为准。
- 写入操作通常需要显式确认参数（如 `--yes`）；入口可见性可用 `app config entry-visibility` 调整。
- 开发机即测试设备时可用 `$CLI install-local` 快速打包并安装当前目录；`$CLI default-volume` 可查看或设置默认卷。
- 上架前在计划支持的 fnOS 版本和硬件架构上做干净设备测试；截图必须是真实应用界面和核心流程，不用占位图。
- 上架材料：最终 `.fpk`、真实图标与界面截图、准确的 manifest 字段；正式包必须签名。

## 14. 注意事项

**构建与预检**

- `fnpack` 子命令、签名参数随版本变化，以执行机 `fnpack --help` 为准；不同环境之间不要互相照抄参数。
- 预检脚本只做轻量静态检查；报 0 error 后 `fnpack build` 仍可能因图标尺寸/格式或字段值非法失败，必须看 build 输出。
- `wizard/` 是否必需随 `fnpack` 版本与模板而变：有些硬校验要求存在，有些视为可选；报缺失时按当前 `fnpack --help` 或官方模板补目录，不要删掉模板自带的 `wizard/`。
- `fnpack build` 要在项目目录内执行，或用 `-d` 指定项目目录。
- 模板脚本目标目录非空时会拒绝执行，重跑前先移走旧目录。
- 图标尺寸、色彩模式、圆角风格需要人工确认，脚本无法完全判定。

**入口与 CGI**

- `index.cgi` 不要依赖 CGI 环境中的 `TRIM_*` 变量；用脚本自身位置反推静态目录更稳，并用真实路径解析确认目标位于静态目录内。
- `index.cgi` 必须有可执行位，否则入口返回 500；CGI 输出用裸 `echo` 输出 `Content-Type`、空行与正文，不要手写 HTTP 状态行。
- 静态文件放 `app/www/`，安装后位于 `<target>/www/`；入口文件放 `app/ui/`。
- 若包内同时存在 `app.tgz`，安装时它可能覆盖 `app/`；带桌面入口的应用应把 `ui/` 放进 `app.tgz` 顶层，并在 manifest 中用 `desktop_uidir` / `desktop_applaunchname` 注册。
- 入口 ID 必须以 appname 为前缀，否则会报 `service name must be a prefix of appname`。
- 入口打不开时按顺序查：`app/ui/config` 的 URL / `gatewayPrefix`、`app/ui/index.cgi` 的 `BASE_PATH`、静态文件是否真的入包、服务进程与端口 / Socket 状态。

**安全与开放 API**

- `TRIM_API_TOKEN` 只留在后端内存，禁止写入文件/日志/URL/前端 bundle；`401` 查 Token，`403` 查 Scope。
- 网关登录态不等于业务授权；管理接口显式检查管理员身份，WebSocket 建连后不允许切换 UID。
- 文件访问先做真实路径边界检查，再按当前用户 ACL 决定读/写/删；检查失败默认拒绝。
- 统一网关 Socket 只放文件名，权限收紧；HTTP/WebSocket 路由都限制在声明前缀内。
- 前端授权回调校验 `state`、`origin` 和消息类型；不要在页面加载时自动弹授权窗口。

**运行与依赖**

- 原生二进制和 Node 原生模块必须与目标架构匹配；跨架构构建时显式下载对应架构的 tarball 并校验完整性，不要依赖 optionalDependencies 自动匹配。
- 依赖运行时（如 Node.js）优先声明为系统依赖，不把整个运行时塞进包里。
- 代理类服务向上游请求使用 `Accept-Encoding: identity`，回浏览器删除 `Content-Encoding` 并重算 `Content-Length`；WebSocket upgrade 必须原样透传上游头和双向数据流，否则前端初始化失败。
- 端口服务暴露在局域网时需自行实现鉴权；不要用 `Referer` 作为鉴权依据。
- 长期数据放在 `TRIM_DATA_SHARE_PATHS` 指向的共享目录；`TRIM_PKGVAR` 只用于日志、PID、缓存等运行数据，升级/卸载时可能丢失。
- 构建成功只说明包结构与文件齐全，不代表应用能跑；安装后还要检查 `app list` / `app status`、入口可达性、数据读写与权限隔离。
- 发布前测试要覆盖主要流程、数据 CRUD、未授权访问拒绝、外部依赖不可用、配置错误和资源不足，而不只是一次安装成功。

## 15. 大型 Node / DSH 类 FPK 实战经验（2026-11-27 实机验证）

本节来自一个自带 Node 运行时、常驻 Web 服务、插件安装与桌面入口的应用，在 fnOS x86/ARM 上的完整排障闭环。适合“应用自带 app.tgz、Node 运行时、常驻 Web 服务、插件安装、桌面入口”的场景。不要依赖恰好有某个现成 fpk 作参考。

### 15.1 入口与 app.tgz 覆盖问题（最容易踩）

- **现象**：安装包里有 `app/ui/config`，但装完没有桌面图标 / `app service list` 没有服务入口。
- **根因**：如果 FPK 根目录同时有 `app.tgz`，安装时系统会用 `app.tgz` 的内容覆盖/替换 `app/` 目录。只把 `ui/` 放在 FPK 根 `ui/` 或 FPK 根 `app/ui/` 都不可靠：
  - 包根 `ui/` 可能被当成普通目录，入口扫描不到；
  - 包根 `app/ui/` 会被 `app.tgz` 覆盖掉；
  - `app.tgz` 里如果没有 `ui/`，最终 `target/ui/` 根本不存在。
- **正确做法（推荐布局）**：把入口文件放进 **app.tgz 顶层 `ui/`**：
  ```text
  app.tgz:
    ui/config
    ui/images/icon_64.png
    ui/images/icon_256.png
    config/...
    app/app_<arch>.tgz     # 架构相关大负载
  ```
  安装后得到 `target/ui/config`，manifest 用 `desktop_uidir=ui`、`desktop_applaunchname=<appname>.Application` 才能注册成功。
- **entry ID 规则**：`app/ui/config` 中入口 ID 必须以 appname 为前缀；改 appname 时必须同步改 `desktop_applaunchname`，否则报 `service name must be a prefix of appname`。

### 15.2 大负载与 install_callback 分工

- 架构相关的大目录（node_modules/server/bin/二进制）不要直接展开进 `app.tgz`，否则包体巨大且容易和 `app/ui` 互相干扰。
- 把负载压成 `app/app_<arch>.tgz` 放 app.tgz 内，由 `cmd/install_callback` 安装后解压到 `${TRIM_APPDEST}`：
  - x86 → `app_amd64.tgz`
  - arm → `app_arm64.tgz`
  - 用 `uname -m` 判断架构。
- `install_callback` 做安装配置：解压负载、导入依赖 PATH、检测 LAN IP、持久化 wizard 变量、渲染 `.sc`、准备长期数据目录和权限。
- `service-setup` 只保留运行期变量：`LOG_FILE/PID_FILE/RUNNER/SERVICE_COMMAND`，不要在安装钩子里做重活。

### 15.3 Node 运行时与跨平台原生模块

- **Node.js 与 DSH 分离**：`install_dep_apps=nodejs_v24`，不内置 Node。生命周期脚本和 launcher 把 `/var/apps/nodejs_v24/target/bin` 加入 PATH。
- **不要假设 npm optionalDependencies 会按目标架构打包**：在 ARM 构建机执行 `npm install <你的 Node 应用包>` 只会拿到 `linux-arm64-gnu`。x86 包必须显式下载 `node-addon-require-builtin-linux-x64-gnu@0.1.10`，ARM 包显式下载 `node-addon-require-builtin-linux-arm64-gnu@0.1.10`。
- `npm install <x64 原生包>` 在 ARM 主机会 EBADPLATFORM。正确做法：从 registry 查元数据，直接下载 tarball，校验 `dist.integrity`（sha512 base64），解压到 `node_modules/<package-name>`。
- 打包后必须检查目标架构 `.node` 文件是否存在，例如 `server/node_modules/node-addon-require-builtin-linux-x64-gnu/prebuilt/linux-x64-gnu-napi-v9.node`。
- DSH 插件管理直接 `spawn pnpm`，即使不内置 Node 也必须内置 pnpm：下载 `pnpm@10.14.0` tarball、校验、解压到 `server/node_modules/pnpm`，创建 `bin/pnpm` 启动器用 nodejs_v24 的 node 执行 `pnpm.cjs`。

### 15.4 Web 服务 / 代理常见致命错误

- **HTML 注入与 Content-Encoding**：代理若改写 HTML（注入 Polyfill/脚本），向上游必须 `Accept-Encoding: identity`，回浏览器必须删除 `Content-Encoding` 并重算 `Content-Length`。否则浏览器报 `net::ERR_CONTENT_DECODING_FAILED`，curl 200 但 DOM 为空、WebUI 打不开。
- **WebSocket upgrade 必须原样透传**：DSH WebUI 通过 `/api/remote.mux` WebSocket 建立 RPC。代理不能伪造 `HTTP/1.1 101` 固定头，必须把上游 status/statusMessage/headers（尤其 `Sec-WebSocket-Accept`）原样写回，正确转发 `head` 后双向 pipe。否则报 `Invalid Sec-WebSocket-Accept`，页面能下载但前端不初始化。
- **浏览器端 loopback 判断**：DSH client 的 `isLoopback` 会让 LAN/iframe 页面拒绝初始化；需要把 client.js 中 `isLoopback` 改为 true。
- **LAN IP 与网关放行**：把本机 LAN IP、推导出的网关 `x.x.x.1` 加入 `--trusted-host`；代理按 LAN 网段放行，应对路由器 IP 伪装。
- **代理监听地址**：只绑定第一个 LAN IP 会导致其他 LAN IP 访问 connection reset。应监听 `0.0.0.0:${wizard_port}`，后端服务监听 `127.0.0.1:${wizard_port+1}`。

### 15.5 长期数据与环境变量

- `TRIM_PKGVAR` 可能在升级/卸载时丢失，只用于运行数据：日志、PID、向导缓存。
- 长期数据必须指向 `TRIM_DATA_SHARE_PATHS`（config/resource 的 data-share，':' 分隔取第一项）：
  - `HOME=<share>`
  - `DSH_HOME=<share>/.dsh`
  - `workspace=<share>`
  - profiles、凭据、插件、用户数据都在该目录。
- 不要在 `TRIM_PKGVAR/data` 做软链当长期方案；升级/卸载后软链和数据可能一起丢。

### 15.6 排障顺序（不要盲改）

1. `app status` 与 `app service list`：是否 running、入口是否注册。
2. `app.tgz` 顶层是否真的有 `ui/config`（安装后 `target/ui/config`）。
3. curl 根页与 assets 是否 200；带浏览器 `Accept-Encoding` 检查是否残留 `content-encoding: gzip`。
4. `ws://<host>:<port>/api/remote.mux` 是否 OPEN。
5. 浏览器 console/network：`ERR_CONTENT_DECODING_FAILED` → HTML 压缩头；`Invalid Sec-WebSocket-Accept` → upgrade 透传；DOM 为空但 HTTP 200 → 前端初始化失败。
6. 插件安装报 `spawn pnpm ENOENT` → 包内缺 pnpm 或 PATH 没有 `target/bin`。
7. 服务启动失败看日志：`No usable native binding` → 缺目标架构原生模块。

### 15.7 安全边界（当前未实现，规划）

当前端口服务模式（3080）在 LAN 内可任意访问。校验飞牛 Web 登录态较困难：CDP 实测 3080 请求不带 5666 的 `osrt/ost` HttpOnly cookie。若未来要加固，可选：
- 静态密码代理页：3080 先显示密码页，校验后设置 12 小时 HMAC session cookie，再注入 DSH cookie。
- 官方统一网关：`gatewayPrefix=/app/<appname>` + `gatewaySocket=app.sock`，复用 NAS 登录态，但改动大。
不要使用 Referer 作为鉴权依据。

---

> 上节为 DSH 环境实测经验，与源 1.5.0 的通用安全审查内容并存；具体命令以本机工具 `--help` 为准。

## 16. 给已有 .fpk 重新签名（2026-12-03 实测）

场景：手上只有别人做的 `.fpk`（如 `ExampleApp-4.1.3-{arm,x86}-webui.fpk`，原包未签名、无 `META-INF/`），要用自己的证书重签。`fnpack` 没有 re-sign 子命令，`fnpack build` 只能吃**源目录**，所以要解包还原再打包。

**正确步骤**（两个架构各做一遍）：
```bash
BASE=./resign && mkdir -p $BASE/{arm,x86}/src $BASE/out/{arm,x86}
# 1) 解包 fpk（它就是 gzip tar）
tar xf ExampleApp-4.1.3-arm-webui.fpk -C $BASE/arm/src
# 2) 关键：把 app.tgz 完整解压到 app/ 目录，并删掉根 app.tgz
#    fnpack build 会重新压缩 app/ 生成 app.tgz；若源目录没有 app/ 会报
#    `lstat /tmp/fnpack.build-*/bin: no such file or directory` 而失败。
mkdir -p $BASE/arm/src/app && tar xf $BASE/arm/src/app.tgz -C $BASE/arm/src/app
rm -f $BASE/arm/src/app.tgz
# 3) 用带证书的包装器签名打包（输出到独立目录，避免覆盖原包）
(cd $BASE/out/arm && $SKILL_DIR/scripts/fnpack build -d $BASE/arm/src)
```

**坑点**：
- 只有 `app/ui/`（不全量解压）会打出 ~120KB 的空壳包，丢掉 bin/www 等 10MB 内容——必须把 app.tgz **完整**解压进 `app/`。
- 重打包 app.tgz 时别用 `tar czf .`（条目变 `./bin`，fnpack 的 lstat 找不到 `bin`）;保留原始 app.tgz 或用不带 `./` 前缀的方式。
- 签名成功的标志：包内有 `META-INF/{checksums.json,developer.crt,signature.json}`，大小与原包接近。`manifest` 里的 `checksum` 字段会被 fnpack 重算，与原包不同属正常。
- `app.tgz` 条目数、manifest 其它字段应与原包一致，可据此验证内容未变。

## 17. 从已有 .fpk 解包改造（改名 / 改配置）并重新签名（2026-12-03 实测）

场景：手上只有现成 `.fpk`，要改包名或配置再重签（本次把 `ExampleApp` 改名 `example-app`，显示名与共享目录名保持 `ExampleApp`）。流程 = 16 的解包重签 + 字段改写。两个架构各做一遍。

**标准步骤**：
```bash
BASE=~/workspace/tx-rename && mkdir -p $BASE/src $BASE/app $BASE/out
# 1) 解包 fpk（gzip tar）到 src，同时把 app.tgz 解压到独立的 app/ 工作目录
tar xf Old.fpk -C $BASE/src
mkdir -p $BASE/app && tar xf $BASE/src/app.tgz -C $BASE/app
# 2) 在 src/ 改 manifest / 根 config/resource；在 $BASE/app 改 app.tgz 内的文件
#    （注意路径：app.tgz 内的文件在 $BASE/app/，不是 src/app/ —— src/app 此时还不存在）
# 3) 把改好的 app/ 复制回 src，删掉旧 app.tgz 和旧签名，再签名打包
rm -rf $BASE/src/app.tgz $BASE/src/META-INF
cp -a $BASE/app $BASE/src/app
(cd $BASE/out && $SKILL_DIR/scripts/fnpack build -d $BASE/src)
```

**改 appname（包名）的字段映射**（务必逐项核对，漏一项就装不上或权限错）：

| 位置 | 字段 | 是否随 appname 改 | 说明 |
| --- | --- | --- | --- |
| manifest | `appname` | **必改** | 新包名 |
| manifest | `desktop_applaunchname` | **必改** | → `<新appname>.Application`，必须与入口 key 一致 |
| manifest | `display_name` | 不改 | 显示名，用户要求的名字单独保持 |
| `app/ui/config` | 入口 key（`.url` 下的对象名） | **必改** | → `<新appname>.Application`；同文件 `title` 是显示名，不改 |
| `config/resource`（**两份**） | `permission.rw/ro` 中的应用用户名 | **必改** | `run-as=package` 省略 username 时系统按 appname 生成应用用户，不改则新应用读不到自己的共享目录 |
| `config/resource`（两份） | `data-share.shares[].name` | 不改 | 共享目录名，用户可见；改名会丢数据/路径 |
| `app/template/settings.tpl` | `/var/apps/<旧名>/shares/...` | 视情况 | 若共享目录名不变则路径不变 |
| `app/www/javascript/*.js` | 产品名/JS 对象名（如 `ExampleApp.xxx`） | 不改 | 属于软件本身，与包名无关 |

**最大的坑：`config/resource` 有两份**
- 一份在 fpk 根 `src/config/resource`，一份在 app.tgz 内 `app/config/resource`；**安装时以 app.tgz 内为准**。
- 只改根那份会漏。两份都要改，改完用 `diff` 或分别 `grep` 确认一致。
- 路径记忆：解包后 app.tgz 内的文件在独立工作目录 `$BASE/app/`，此时 `src/app/` 还不存在；先把所有改动做在 `$BASE/app/`，最后 `cp -a $BASE/app $BASE/src/app` 才生成 `src/app/`。顺序搞反会报 `FileNotFoundError: src/app/config/resource`。

**验证清单**（交付前必做）：
- `tar xOf new.fpk manifest | grep -E 'appname|display_name|desktop_applaunchname|platform'`
- `tar tf new.fpk | grep META-INF` → 三文件齐全才算签名
- 解包新 fpk 的 app.tgz，核对入口 key、共享目录 `name`、rw 用户名、settings.tpl 路径
- `tar tf app.tgz | wc -l` 与原包一致，确认没丢 bin/www 等大文件
- `fnpack build` 前跑 `check_fpk_project.py`，应 0 error


## 18. 子技能：从 Docker 镜像提取应用并打成 fpk

只发布 Docker 镜像、商店没有对应版本时，用子技能 `subskills/docker-image-to-fpk/`（2026-12-05 实机验证，transmission 4.1.4）：

- `subskills/docker-image-to-fpk/SKILL.md` — 三条前置判断（架构 / libc / glibc 版本）、musl 自带 loader 与 glibc RPATH 两条启动路线、fpk 组装清单、验证步骤与常见坑。
- `subskills/docker-image-to-fpk/scripts/extract_from_image.sh` — 一条命令取二进制 + 依赖实体 + soname 软链 + musl 加载器 + `ossl-modules`；支持 `PLATFORM=linux/amd64` 跨架构取文件。已在 linuxserver/transmission:4.1.4 实测通过。
- `subskills/docker-image-to-fpk/references/case-transmission-4.1.4.md` — 实测案例：Alpine/musl 二进制的 403 白名单根因、daemon 退出写回配置要 `stop → 改 → start`、`settings.json` 权限坑、`app install-fpk` 带非空向导参数 10030 的对照结论。

要点速记：

- musl 镜像（`/lib/ld-musl-*.so.1`）**不要改二进制**，用 `lib/ld-musl-*.so.1 --library-path lib bin/app` 启动；glibc 镜像用 `patchelf --set-rpath '$ORIGIN/../lib'`。
- 依赖用**镜像内的** ldd / loader `--list` 解析，宿主 ldd 对 musl 二进制会给假结果。
- `app/lib` 的 soname 软链必须保留；用到 OpenSSL 3 provider 要带 `ossl-modules` 并 `export OPENSSL_MODULES`。
- 镜像里的 s6-overlay / entrypoint / supervisord 全部丢弃，生命周期交给 `cmd/main`。

## 19. 参考资料（按需加载，不要一次全读）

### 19.1 官方文档快照（2026-12-03 重抓，Markdown 版）

> 原 `.txt` 抓取快照已由重抓的 `.md` 替换并删除；首页索引 `references/docs-index.md` 含官方 llms.txt 目录与「本地文件 ↔ 官方页面」对照表。文本无变化时按文件名查阅；判断接口/字段是否变更先看 `references/update-log__index.md`。

- `references/docs-index.md` — 官方文档索引 + 本地快照对照表（先读这个找文件）
- `references/guide__index.md`、`references/ai-guide__index.md` — 开发者文档总览、把文档/开放 API 交给 AI 助手的方式
- `references/quick-started__prerequisites.md`、`create-application.md`、`test-application.md`、`publish-application.md`、`app-signing.md` — 从准备到上架完整路径（签名另见 `quick-started__app-signing.md`）
- `references/cli__fnpack.md`、`references/cli__appcentercli.md` — fnpack 打包签名 / appcenter-cli 装机测试
- `references/core-concepts__*.md` — manifest、privilege、resource、app-entry、index-cgi（旧页面）、gateway-registration、wizard、dependency、middleware、runtime、icon、framework、environment-variables
- `references/api__*.md` — 开放 API 全系列：overview、calling、error-codes、platform-config、authorization（overview/shared-access/user-access/file-acl/path-convert）、page（routing/ui）
- `references/examples__native.md`、`references/examples__docker.md` — Native / Docker 完整案例
- `references/faq__index.md` — 常见问题（platform、权限、上架审核等高频坑）
- `references/update-log__index.md` — 官方文档与开放 API 更新日志
- 注意：`core-concepts__index-cgi.md` 是旧版页面，官方已下线（原地址跳转统一网关），文件内保留旧要点。

### 19.2 本地整合开发 / 审查资料（来自 fnos-developer + fnos-app-development）

> 与官方快照互补；版本、地址、新增 API 以官方文档与本机 `fnpack --help` 为准。

- `references/dev-guide.md` — 应用框架、manifest 全字段、权限、资源、环境变量、生命周期脚本（按意图读对应章节）
- `references/advanced.md` — 访问模型决策、统一网关与 WebSocket、应用入口进阶、index.cgi、依赖、中间件、运行时、图标规范
- `references/open-api.md` — 完整开放 API 参考：Scope、JS SDK（`@trimjs/web-app`）、后端 Unix Socket API、共享/用户授权、ACL、路径转换、页面路由/交互、平台配置、错误码
- `references/open-api-fnos-developer.md` — 开放 API 另一份官方快照（2026-08-06），用于交叉核对
- `references/examples.md` — HelloFnos 完整流程、CGI 模板、后端/前端调用、网关型 Native 骨架、Docker 要点
- `references/build-test.md` — 构建、安装、权限、开放 API、生命周期、常见问题定位、发布前测试矩阵
- `references/release.md` — 安装测试、入口排查、重复测试循环、上架流程与发布材料
- `references/security-review.md`、`references/package-model.md` — 安全审查清单、应用包模型
- `references/GENERATION.md` — 来源 / 快照版本与「生成层 / 手写层」边界说明

### 19.3 可复制工程模板（`templates/`）

- `templates/static-cgi/` — 本地实测的静态 / index.cgi 起手模板（见第 12 节）
- `templates/workbuddy/` — 来自 fnos-developer 的 8 个模板，按场景选用：
  | 模板 | 用途 |
  | --- | --- |
  | `manifest.template` | manifest 字段骨架 |
  | `privilege.package.json` / `resource.user-files.json` | package 运行身份 / 用户文件授权所需 api-scope |
  | `ui.cgi.json` / `ui.gateway.json` | index.cgi 入口 / 统一网关入口 |
  | `cmd-main.sh` | 带 PID、日志、Socket 的生命周期脚本骨架 |
  | `node-trim-api-client.mjs` | 后端经 Unix Socket 调用开放 API 的 Node 客户端（需替换 appName 并收敛 req 白名单） |
  | `frontend-auth-flow.ts` | 前端 `@trimjs/web-app` 授权回调 / state / origin 校验流程 |

### 19.4 按需加载索引（任务关键词 → 文件）

| 任务关键词 | 优先加载 |
| --- | --- |
| 开放 API、Scope、JS SDK、后端 Unix Socket、文件授权、ACL、convertPath、错误码 | `references/api__*.md`（ overview / calling / authorization / page / error-codes / platform-config）；交叉核对 `references/open-api.md` |
| 生命周期、install_callback、cmd/main、PID、守护进程、目录删除边界 | `references/dev-guide.md` 对应章节 + `references/advanced.md` + 本文件第 8 节 |
| 统一网关、WebSocket、X-Trim-*、入口、fileTypes | `references/core-concepts__gateway-registration.md`、`core-concepts__app-entry.md` + `references/advanced.md` |
| 测试矩阵、排错（入口打不开 / 401 / 403 / 授权成功但读不到文件）、上架材料 | `references/quick-started__test-application.md`、`quick-started__publish-application.md`、`references/faq__index.md` |
| 索引 CGI 入口（旧版） | `references/core-concepts__index-cgi.md`（官方已下线页面的旧要点） |
| 签名 / 证书导入 | `references/quick-started__app-signing.md` + `references/quick-started__create-application.md` |
| 写 manifest / privilege / resource / UI / 后端 API / 前端授权代码 | `templates/workbuddy/` 对应模板 |
| 安全审查 | 本文件第 7 节 + `references/development-safety.md`、`security-review.md`；启发式扫描用 `scripts/validate_fnos_security.py` |
| 从 Docker 镜像提取二进制 / 商店没有的软件 / musl 或 glibc 启动 | `subskills/docker-image-to-fpk/SKILL.md` + 提取脚本 + 案例 |
