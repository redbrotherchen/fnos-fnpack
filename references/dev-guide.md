# 飞牛 fnOS 应用开发指南（核心概念）

本文件覆盖 fnOS 应用开发的核心概念：准备工作、应用框架、manifest、权限、资源、环境变量与生命周期脚本。阅读顺序建议：先理解「应用框架」，再掌握「manifest / 权限 / 资源 / 环境变量」，最后落地到「生命周期脚本」。

## 1. 平台背景

飞牛 fnOS 是一款 NAS 操作系统，目标定位为“存储系统界的 Windows”。应用开放平台面向家庭与中小企业场景（娱乐、数据管理、备份协作、本地 AI、文件共享等）。

应用以「包」的形式分发，安装后运行在 `/var/apps/{appname}` 目录下。

## 2. 准备工作（Prerequisites）

开发第一个应用前需要两类环境：

- **飞牛 fnOS 测试设备**：已完成首次初始化、可用管理员账号登录、开发电脑可网络访问、至少一块可用存储空间。建议用专门测试机，不要存放重要数据。
- **开发电脑**：代码编辑器/IDE、终端、到测试设备的网络访问，按需安装 Node.js / Python / Java / Go 等运行时。

访问权限：测试通常需要管理员权限（安装卸载本地包、使用测试安装入口、查看日志）。

CLI 工具：
- `fnpack`：本地创建项目、打包为 `.fpk`
- `appcenter-cli`：在 fnOS 设备上安装本地包、管理测试

## 3. 应用框架（安装后的目录结构）

安装后目录（位于 `/var/apps/{appname}`）：

```
/var/apps/{appname}
├── cmd/                  # 生命周期脚本（安装/启动/升级/卸载/配置）
│   ├── install_init
│   ├── install_callback
│   ├── main              # 处理 start/stop/status
│   ├── upgrade_init
│   ├── upgrade_callback
│   ├── uninstall_init
│   ├── uninstall_callback
│   ├── config_init
│   └── config_callback
├── config/
│   ├── privilege         # 运行用户模式（JSON）
│   └── resource          # 资源与 API Scope 声明（JSON）
├── manifest              # 应用包基础信息（无扩展名）
├── ICON.PNG
├── ICON_256.PNG
├── target  -> /vol{n}/@appcenter/{appname}   # 应用文件与运行资源
├── etc    -> /vol{n}/@appconf/{appname}      # 应用配置
├── var    -> /vol{n}/@appdata/{appname}      # 需持久化的运行数据
├── tmp    -> /vol{n}/@apptemp/{appname}      # 临时文件
├── home   -> /vol{n}/@apphome/{appname}      # 应用用户数据
├── meta
├── shares/               # config/resource 中声明的共享目录软链
└── wizard/               # 安装/升级/卸载/配置时的用户表单
    ├── install
    ├── upgrade
    ├── uninstall
    └── config
```

**关键目录用途**：
- `target`：已安装的应用文件和运行资源。
- `etc`：应用配置。
- `var`：应用重启后需保留的运行数据。
- `tmp`：临时文件。
- `home`：应用用户数据。
- `shares`：在 `config/resource` 中声明的共享目录。
- `cmd`：生命周期脚本。
- `wizard`：安装/升级/卸载/配置时使用的用户表单。

**重要**：一律使用 `TRIM_APPDEST`、`TRIM_PKGETC`、`TRIM_PKGVAR` 等环境变量定位路径，不要硬编码 `/var/apps/...`。

## 4. manifest（应用包描述文件）

`manifest` 放在应用包根目录，无扩展名。字段如下：

### 基础信息
- `appname`：应用唯一标识（必填）。
- `version`：版本，如 `1.0.0` 或 `2.1.3-beta`。
- `display_name`：在应用中心/设置/界面显示的名称。
- `desc`：应用描述，必要时可用 HTML。
- `source`：来源，第三方应用用 `thirdparty`。

### 平台支持
- `platform`：`x86` / `arm` / `all`。仅当不包含特定架构二进制时才用 `all`。

### 开发者信息
- `maintainer` / `maintainer_url`
- `distributor` / `distributor_url`（发布者与开发者不同时填写）

### 兼容范围
- `os_min_version`：支持的最低 fnOS 版本。
- `os_max_version`：支持的最高版本（如有明确上限）。

### 运行控制
- `ctl_stop`：`true` 显示启动/停止/状态；`false` 隐藏。静态页面、配置型应用用 `false`。

### 安装
- `install_type`：空值=用户选择存储位置；`root`=安装到系统分区。
- `install_dep_apps`：依赖应用，多个用 `:` 分隔，版本用 `>` 声明最低，如 `database>2.2.2:cache`。

### 桌面集成
- `desktop_uidir`：UI 目录，相对应用目录，默认 `ui`。
- `desktop_applaunchname`：多入口时，指定从应用卡片打开的入口 ID（须与 `{desktop_uidir}/config` 中定义一致）。

### 端口
- `service_port`：应用服务端口。
- `checkport`：是否在启动前检查端口，默认 `true`。

### 授权
- `disable_authorization_path`：`false` 显示授权目录设置；`true` 隐藏。仅当应用不需要用户选择文件/目录时设 `true`。

### 更新说明
- `changelog`：更新时展示的说明，面向用户、简洁。

### 示例
```ini
appname=HelloFnos
version=1.0.0
display_name=Hello fnOS
desc=一个最小的飞牛 fnOS 应用。
source=thirdparty
platform=all

maintainer=Example Team
maintainer_url=https://example.com

os_min_version=1.2.0

desktop_uidir=ui
desktop_applaunchname=HelloFnos.Application

ctl_stop=false
checkport=false
```

服务类应用需声明 `service_port`，并按是否允许用户手动启停来设置 `ctl_stop`。

## 5. 应用权限（config/privilege）

`config/privilege` 定义应用以哪个用户运行，应使用满足需求的最小权限。

### 包用户（推荐默认）
```json
{
  "defaults": { "run-as": "package" },
  "username": "myapp_user",
  "groupname": "myapp_group"
}
```
- `run-as: package`：以专用应用用户运行，默认与系统级权限隔离。
- `username` / `groupname`：省略时由 `manifest.appname` 生成。
- `join-groups`（可选）：加入附加系统用户组，用于访问受组权限保护的资源（如 `video`、`render`）。只加入确实需要的组。

### Root 模式（谨慎使用）
```json
{
  "defaults": { "run-as": "root" },
  "username": "myapp_user",
  "groupname": "myapp_group"
}
```
仅在生命周期脚本确实需要执行特权准备任务时使用（如系统集成、访问包用户无法处理的设备）。长期运行并对外提供访问的进程应尽量以非 root 运行，Root 脚本可用 `runuser` 降权：
```bash
runuser -u "$TRIM_USERNAME" -- /var/apps/myapp/target/server/myapp
```

### 用户文件访问
应用默认无用户文件广泛访问权限。需读取/写入用户数据时，应由用户明确授权目录（应用设置授权，或在 `config/resource` 声明共享数据目录）。

### 权限建议
- 默认 `run-as=package`。
- 仅在访问特定组保护资源时用 `join-groups`。
- 避免长期运行或面向用户的进程用 Root。
- 仅在业务流程需要时请求用户文件访问；否则应用数据保存在应用目录内。
- 文件路径、请求参数、用户 ID 一律视为不可信输入。

## 6. 应用资源（config/resource）

`config/resource` 声明应用需要的系统资源和集成能力，应只包含实际使用的能力。

### 共享数据目录（data-share）
```json
{
  "data-share": {
    "shares": [
      { "name": "myapp/documents" },
      { "name": "myapp/backups" }
    ]
  }
}
```
- `name`：共享路径名称。安装时系统自动创建。
- `permission`（可选）：给其他用户/应用配置访问。`rw` 读写、`ro` 只读。
```json
{ "name": "myapp/documents", "permission": { "rw": ["other_app_user"], "ro": ["report_reader"] } }
```
共享目录使用 Windows ACL 模型（非 POSIX ACL）。应用通过 `TRIM_DATA_SHARE_PATHS` 环境变量获取路径，或通过 `/var/apps/myapp/share/` 下软链访问（如 `/var/apps/myapp/share/documents`）。建议用应用名作为顶级目录减少冲突。

### 系统链接（usr-local-linker）
将命令/库/配置暴露到标准系统位置：
```json
{
  "usr-local-linker": {
    "bin": ["bin/myapp-cli"],
    "lib": ["lib/mylib.so"],
    "etc": ["etc/myapp.conf"]
  }
}
```
- `bin` → `/usr/local/bin/`，`lib` → `/usr/local/lib/`，`etc` → `/usr/local/etc/`。
- 避免 `cli`/`server`/`tool` 等通用名称，建议带应用标识（如 `myapp-cli`）。

### Docker 项目（docker-project）
```json
{
  "docker-project": {
    "projects": [ { "name": "myapp-stack", "path": "docker" } ]
  }
}
```
- `name`：Compose 项目名称；`path`：相对 `app` 目录，含 `docker-compose.yaml`。
- 适合多服务、依赖数据库/缓存、需受控运行环境的应用。

## 7. 环境变量

### 应用信息
- `TRIM_APPNAME`、`TRIM_APPVER`、`TRIM_OLD_APPVER`、`TRIM_APP_STATUS`（INSTALL/START/UPGRADE/UNINSTALL/STOP/CONFIG）

### 应用路径
- `TRIM_APPDEST`（target）、`TRIM_PKGETC`（配置）、`TRIM_PKGVAR`（运行数据）、`TRIM_PKGTMP`（临时）、`TRIM_PKGHOME`（用户数据）、`TRIM_PKGMETA`、`TRIM_APPDEST_VOL`

### 用户与权限上下文
- `TRIM_USERNAME` / `TRIM_GROUPNAME` / `TRIM_UID` / `TRIM_GID`：专用应用用户
- `TRIM_RUN_USERNAME` / `TRIM_RUN_GROUPNAME` / `TRIM_RUN_UID` / `TRIM_RUN_GID`：当前执行脚本的用户（特权操作中可能不同）

### 网络与资源
- `TRIM_SERVICE_PORT`：`manifest.service_port`
- `TRIM_DATA_SHARE_PATHS`：数据共享路径，`:` 分隔
- `TRIM_DATA_ACCESSIBLE_PATHS`：用户授权可访问路径，`:` 分隔

### 开放 API 认证
- `TRIM_API_TOKEN`：调用开放 API 的 token（见 open-api.md，每次从环境变量读取，勿持久化/暴露给前端）

### 日志与临时文件
- `TRIM_TEMP_LOGFILE`：生命周期脚本输出用户可见错误的临时日志（失败退出前写入清晰信息）
- `TRIM_TEMP_UPGRADE_FOLDER`、`TRIM_PKGINST_TEMP_DIR`、`TRIM_TEMP_TPKFILE`

### 系统上下文
- `TRIM_SYS_VERSION`（完整）、`TRIM_SYS_VERSION_MAJOR/MINOR/BUILD`、`TRIM_SYS_ARCH`、`TRIM_KERNEL_VERSION`、`TRIM_SYS_MACHINE_ID`、`TRIM_SYS_LANGUAGE`

### 向导变量
- 向导收集的值变成环境变量，无 `TRIM_` 前缀，如 `db_port`。名称应清晰稳定。

### 建议
- 自定义向导变量不用 `TRIM_` 前缀。
- 使用路径变量前先检查目录存在。
- Shell 中引用变量加引号。
- 向导值与请求值视为不可信输入。

## 8. 生命周期脚本（cmd/）

fnOS 在安装、启动、更新、配置变更、卸载时调用 `cmd/` 下脚本。脚本应尽量具备可重复执行能力（安装/升级/配置流程都可能被重新执行）。

| 脚本 | 触发时机 |
|------|----------|
| `install_init` | 安装文件应用前 |
| `install_callback` | 安装文件应用后 |
| `main` | 处理 `start`/`stop`/`status` |
| `upgrade_init` | 升级前 |
| `upgrade_callback` | 升级后 |
| `uninstall_init` | 卸载前 |
| `uninstall_callback` | 卸载清理后 |
| `config_init` | 配置变更应用前 |
| `config_callback` | 配置变更应用后 |

### 运行控制（cmd/main）
```bash
#!/bin/bash
case "$1" in
  start)  # 启动服务; exit 0 ;;
  stop)   # 停止服务; exit 0 ;;
  status) # 运行中返回 0，未运行返回 3 ;;
  *) exit 1 ;;
esac
```
退出码：`0` 成功（status 中表示运行中）、`1` 失败、`3` 在 status 中表示未运行。静态应用可在 manifest 设 `ctl_stop=false` 隐藏运行控制。

### 用户可见错误
生命周期脚本返回失败码前，将清晰错误信息写入 `TRIM_TEMP_LOGFILE`：
```bash
if [ ! -f "$TRIM_PKGETC/config.conf" ]; then
  echo "Missing configuration file." > "$TRIM_TEMP_LOGFILE"
  exit 1
fi
```
信息应简短可执行，可能在安装/启动/升级/配置中展示给用户。

### 典型 cmd/main 示例
```bash
#!/bin/bash
case "$1" in
  start)
    echo "Starting $TRIM_APPNAME $TRIM_APPVER"
    [ ! -f "$TRIM_PKGETC/config.conf" ] && cp "$TRIM_APPDEST/config.conf.example" "$TRIM_PKGETC/config.conf"
    cd "$TRIM_APPDEST"
    ./myapp --config "$TRIM_PKGETC/config.conf" --data "$TRIM_PKGVAR" --port "$TRIM_SERVICE_PORT" --log "$TRIM_TEMP_LOGFILE" &
    ;;
  status)
    pgrep -f "myapp.*$TRIM_SERVICE_PORT" > /dev/null && exit 0 || exit 3
    ;;
  stop)
    pkill -f "myapp.*$TRIM_SERVICE_PORT"
    ;;
  *)
    echo "Unknown command: $1" > "$TRIM_TEMP_LOGFILE"
    exit 1
    ;;
esac
```
