# 案例：linuxserver/transmission:4.1.4（Alpine/musl/arm64）→ 飞牛 fpk

时间：2026-12-05。目标机：一台 arm64 飞牛（fnOS 1.2.1202，glibc）。产物：
`transmission-daemon-4.1.4-1-arm-wizard-signed.fpk`（本机工作目录）
（12.9 MB，RSA-SHA256 已签名，sha256 `342b17e9…34eb31`）。

## 1. 判断

| 项 | 结果 | 依据 |
| --- | --- | --- |
| 架构 | arm64 | 本机 aarch64，`docker manifest inspect` 确认镜像有 arm64 |
| libc | musl（Alpine） | 镜像内存在 `/lib/ld-musl-aarch64.so.1` |
| 直接跑 | 不行 | 飞牛是 glibc，`/lib/ld-musl-aarch64.so.1` 不存在，执行报「No such file or directory」 |
| 结论 | 路线 A：自带 loader + `--library-path` | 不改二进制，启动时指定 |

## 2. 提取

```bash
IMG=ghcr.io/linuxserver/transmission:4.1.4
CID=$(docker create "$IMG")
mkdir -p build-4.1.4/bin build-4.1.4/lib
for b in transmission-daemon transmission-cli transmission-create \
         transmission-edit transmission-remote transmission-show; do
  docker cp "$CID:/usr/bin/$b" build-4.1.4/bin/
done
```
依赖用**镜像内的** loader 解析（宿主 glibc 的 ldd 对 musl 二进制会说谎）：

```bash
docker run --rm --entrypoint /lib/ld-musl-aarch64.so.1 "$IMG" --list /usr/bin/transmission-daemon
```
逐个 `docker cp` 实体（realpath）到 `lib/`，再按 soname 建软链。最终 **6 个二进制 + 34 个库文件**，含：

```
ld-musl-aarch64.so.1  libcrypto.so.3  libssl.so.3  libcurl.so.4.8.0  libcares.so.2.19.8
libnghttp2.so.14.30.0  libidn2.so.0.4.0  libunistring.so.5.2.1  libpsl.so.5.3.5
libbrotlicommon/libbrotlidec/libdeflate/libzstd/libz/libevent-2.1/libgcc_s/libstdc++
ossl-modules/legacy.so
```

## 3. fpk 组装（以 4.1.1 商店包为骨架）

飞牛商店的 `transmission-daemon 4.1.1-1 arm` 包结构与它差得不多，直接沿用它的 `manifest` / `config/` / `wizard/` / `app/www`（WebUI），只换 `app/bin`、`app/lib`、`cmd/main`：

- `manifest`：`platform = arm`，`version = 4.1.4-1`，`changelog` 注明来源镜像与 tag。
- `cmd/main` 关键片段：

```sh
APP_BIN="${TRIM_APPDEST}/bin/transmission-daemon"
MUSL_LOADER="${TRIM_APPDEST}/lib/ld-musl-aarch64.so.1"
APP_LIB="${TRIM_APPDEST}/lib"
export OPENSSL_MODULES="${APP_LIB}/ossl-modules"
CMD="${MUSL_LOADER} --library-path ${APP_LIB} ${APP_BIN} --config-dir ${DATA_DIR} --pid-file ${PID_FILE} --logfile ${LOG_FILE}"
bash -c "${CMD}" >> "${LOG_FILE}" 2>&1 &
```

- 镜像里的 s6-overlay、`/etc/s6-overlay`、`docker-entrypoint` 全部丢掉，生命周期由 `cmd/main`（start/stop/status）负责。
- 配置/种子放 `TRIM_DATA_SHARE_PATHS` 下的 `Transmission/`（共享目录，升级卸载不丢），日志/PID 放 `TRIM_PKGVAR`。

## 4. 验证

```bash
build-4.1.4/lib/ld-musl-aarch64.so.1 --library-path build-4.1.4/lib \
    build-4.1.4/bin/transmission-daemon --version     # -> Transmission 4.1.4 (a6d907d9ea)
```
装机后：`app status` = running，WebUI HTTP 200，RPC `session-get` 返回 `version 4.1.4`、`rpc-version 19`。

## 5. 踩过的坑（都写进了 `cmd/main`）

1. **WebUI 403**：Transmission 4.1.x 的 `rpc-host-whitelist` 默认只放行 localhost。要给 `rpc-host-whitelist` 写**具体 CIDR**（如 `<你的局域网>/24`），`*` 会被当非法值清空回退到 localhost；旧的 `rpc-whitelist-enabled: true` 也会生效，必须置 false。
2. **daemon 退出会写回配置**：`settings.json` 里的白名单在进程退出时被覆盖回 localhost。所以 `cmd/main` 里加了 `fix_whitelist()`，每次 start/stop 都重写；改配置必须 `stop → 改文件 → start`。
3. **安装后首次自动启动绕过 start 分支**：会 403，需要一次 `app stop` + `app start`。之后多次 stop/start 实测都正常。
4. **settings.json 权限**：早期为防写回设了 `chmod 444`；启用密码认证后 444 会让 daemon 无法把明文密码哈希化写回，且其他人可读密码。改成 `600`，白名单由 `fix_whitelist()` 保证，不靠只读锁。
5. **命令行带向导参数装不上（10030）**：这台 NAS 上 `app install-fpk --custom-parameters` 只要传**非空**字段数组，服务端 `POST /app-center/v1/install/task` 就返回 `{"code":10030,"msg":""}`；传 `[]` 能装，但带 wizard 的包会因缺字段报 19000。对照实验（带/不带 wizard、字段名/值格式、版本号、带不带 `--volume-id`）全部复现，结论是 app-center 对本地 fpk 带参安装的限制，与包无关。
6. **dry-run 确认必填字段**：`install_info.wizardInfo.wizardContent` 与包内 `wizard/install` 一一对应——`user_name`(text, `admin`)、`user_password`(password, 空)、`rpc_port`(text, `9091`) 三个都必填；`initValue` 只对 UI 安装生效，命令行必须自己把三个值都传。

## 6. x86 侧参考

同项目的 `transmission-4.0.5-33-x86.fpk`（群晖/矿神 SPK 风格）演示了另一条路线：包内自带 `lib/`，二进制 `RPATH` 写死到 `/var/packages/transmission/target/lib`。搬到 fnOS 必须把 RPATH 改成 `$ORIGIN/../lib`（`patchelf --set-rpath`），否则路径不存在直接启动失败。
