---
name: docker-image-to-fpk
version: "1.0.0"
display_name: "从 Docker 镜像提取应用并打成 fnOS fpk"
description: |
  把一个只在 Docker 镜像里发布的程序（Alpine/musl 或 Debian/glibc 镜像）取出二进制与依赖库，装进飞牛 fnOS 的 .fpk 包里，用自带加载器或 RPATH 启动，并保留安装向导与签名。当用户说「从 docker 镜像提取二进制」「把 xxx 镜像里的程序做成飞牛应用」「官方没出 fpk，但镜像里有」时使用。
description_zh: |
  从 Docker 镜像提取应用二进制与依赖库，重组成飞牛 fnOS .fpk（含 musl/glibc 两条路线、依赖解析、启动脚本、向导与签名、验证与常见坑）。
description_en: |
  Extract an app's binaries and shared libraries from a Docker image (musl or glibc) and repackage them as a fnOS .fpk, with loader/RPATH startup, wizard, signing, and verification.
agent_created: true
metadata:
  tags: [fnos, fpk, docker, musl, glibc, 提取, 重打包, transmission]
  category: development
  parent_skill: fnos-fnpack
---

# 从 Docker 镜像提取应用并打成 fpk

适用场景：软件只发布 Docker 镜像（linuxserver、官方 Docker 镜像、GHCR 社区镜像），飞牛应用商店没有对应版本，或商店版本太旧。
本文档是 `fnos-fnpack` 的子技能，打包/签名/装机部分沿用父技能，这里只讲「怎么把镜像里的东西安全、可运行地搬出来」。

`$SKILL_DIR` = 本文件所在目录。

## 0. 先做三个判断（决定后面全部路线）

```bash
IMG=ghcr.io/linuxserver/transmission:4.1.4
docker manifest inspect "$IMG" | grep -E '"architecture"|"os"' | sort -u   # 有哪些架构
docker run --rm --entrypoint /bin/sh "$IMG" -c 'cat /etc/os-release; ls -l /lib/ld-* /lib64/ld-* 2>/dev/null'
```

1. **架构**：飞牛常见 x86_64（`x86`）与 arm64（`arm`）。镜像架构必须与 manifest 的 `platform` 一致，`all` 只适用于没有原生二进制的包。
2. **libc 类型**（决定启动方式）：
   - `/lib/ld-musl-*.so.1` 存在 → **musl（Alpine）**，飞牛是 glibc，**必须自带 loader**，见路线 A。
   - `/lib64/ld-linux-*.so.*` 存在 → **glibc（Debian/Ubuntu）**，检查 glibc 版本要求，见路线 B。
3. **glibc 版本要求**（仅路线 B）：`objdump -T <bin> | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -3`，要求不能高于飞牛系统 glibc 版本。

## 1. 取镜像内容（不运行容器）

推荐 `docker create` + `docker cp`：只解层，不需要容器能跑起来，跨架构也能取文件。

```bash
CID=$(docker create --platform linux/arm64 "$IMG")
docker cp "$CID":/usr/bin/transmission-daemon ./bin/
docker rm -f "$CID"
```
要一次取全（二进制 + 依赖 + loader），用本目录脚本：

```bash
$SKILL_DIR/scripts/extract_from_image.sh ghcr.io/linuxserver/transmission:4.1.4 ./build /usr/bin/transmission-daemon
# 输出：build/bin/<binaries>  build/lib/<so + soname 软链>  build/lib/ld-musl-*.so.1（musl 镜像）
```

没有 docker 时的等价做法（rootless / CI 环境）：

```bash
crane export "$IMG" /tmp/img.tar          # 或 skopeo copy docker://$IMG dir:/tmp/img
mkdir -p /tmp/img && tar -C /tmp/img -xf /tmp/img.tar      # 多层的层 tar 依次解开
```

## 2. 路线 A：musl 镜像（Alpine）——自带 loader 启动

飞牛系统是 glibc，musl 二进制直接执行会报 `No such file or directory`（实际是解释器路径不存在），所以**不要改二进制**，用加载器显式指定库路径：

```bash
LD=/path/app/lib/ld-musl-aarch64.so.1
$LD --library-path /path/app/lib /path/app/bin/<bin> --version      # 验证
```
包内布局与 `cmd/main` 写法（父技能 §8 生命周期脚本）：

```sh
APP_BIN="${TRIM_APPDEST}/bin/transmission-daemon"
MUSL_LOADER="${TRIM_APPDEST}/lib/ld-musl-aarch64.so.1"
APP_LIB="${TRIM_APPDEST}/lib"
export OPENSSL_MODULES="${APP_LIB}/ossl-modules"     # 用到 OpenSSL 3 provider 时必需
bash -c "${MUSL_LOADER} --library-path ${APP_LIB} ${APP_BIN} --config-dir ${DATA_DIR} ..." >> "${LOG_FILE}" 2>&1 &
```
要点：加载器用**绝对路径**；`--library-path` 只影响本次进程，不改系统；`ld-musl-*` 必须随包携带；`ossl-modules/` 里有 provider 时单独带上并设 `OPENSSL_MODULES`。

替代方案（需要能写二进制时）：`patchelf --set-interpreter $LIB/ld-musl-aarch64.so.1 --set-rpath '$ORIGIN/../lib' bin/<bin>`。改二进制不利于核对，优先用加载器方式。

## 3. 路线 B：glibc 镜像——RPATH 或 loader

```bash
patchelf --set-rpath '$ORIGIN/../lib' bin/<bin>            # 首选，二进制自包含
# 或运行期：LD_LIBRARY_PATH=${APP_LIB} bin/<bin>
```
注意：`$ORIGIN` 用单引号防止被 shell 展开；glibc 版本高于目标机时会报 `GLIBC_2.xx not found`，只能选更老的镜像版本或静态构建，别硬塞高版本 libc。

## 4. 组装 fpk

最省事的办法是**拿同款商店包做骨架**（`fnos-store` 下载 arm/x86 包，解开取 `manifest`/`config/`/`wizard/`/`app/www`），只替换 `app/bin`、`app/lib`、`cmd/main`：

```bash
unzip -o store-app.fpk -d unpack          # 或 tar xf（fpk 是 tar 格式）
tar xzf unpack/app.tgz -C unpack/app      # 再解 app
# 替换二进制/库，改写 cmd/main 的启动行，保留 wizard/{install,config,uninstall}
```
清单（缺一不可）：
- `manifest`：`platform` 改对、`version` 递增、`changelog` 写清楚来源镜像与 tag。
- `app/bin`、`app/lib`：库的 **soname 软链**（`libcurl.so.4 -> libcurl.so.4.8.0`）必须保留，tar 打包别用 `--dereference` 也别丢链接。
- `cmd/main`（+ `install_init/install_callback/config_init/config_callback/upgrade_*`/`uninstall_*`）：启动方式换成路线 A/B。
- `wizard/`：要用户在安装时填用户名/端口/密码，就照 `core-concepts__wizard.md` 写；`initValue` 只是 UI 预填值。
- 不要搬镜像里的 s6-overlay / entrypoint / supervisord，那些是容器编排层，fpk 生命周期由 `cmd/main` 负责。

打包签名（父技能 §13）：

```bash
cd pkg && fnpack build -d . --key developer.key --cert developer.crt
```

## 5. 必须做的验证

```bash
# 1) 解释器与依赖是否自洽
readelf -l build/bin/<bin> | grep -i interpreter
readelf -d build/bin/<bin> | grep -E 'NEEDED|RUNPATH'
# 2) 全部依赖可解析（musl 用 loader 自己的 --list）
$LD --library-path build/lib build/bin/<bin> --version
# 3) 包内结构
tar tzf out.fpk | grep -E 'wizard/|cmd/main|META-INF/signature' ; tar tzf app.tgz | grep -c '^lib/'
# 4) 装机后
fnos-cli app install-fpk out.fpk --volume-id N --yes ; fnos-cli app status <app> ; curl -s -o /dev/null -w '%{http_code}' http://<ip>:<port>/
```
- 缺库时错在「loader 找不到某个 soname」，先补库，不要改系统。
- 本机跑得起来不等于目标机能跑：**架构 + glibc/musl + 库版本**三件都对了才算。

## 6. 常见坑

- **把 `ldd` 当通用工具**：glibc 的 `ldd` 对 musl 二进制会报错或给假结果；用容器内自己的 `ldd`，或 musl loader 的 `--list`。
- **只拷 `libfoo.so.1` 不拷 `libfoo.so.1.2.3`**：`docker cp` 复制软链会得到悬空链接，脚本会把 realpath 一起拷并重建 soname。
- **漏 `ossl-modules`/证书**：OpenSSL 3 的 provider、`/etc/ssl/certs` 缺失会表现为「HTTPS 请求直接失败」；需要 TLS 时把 `ca-certificates` 的 cert 目录一起带（或让应用用包内路径）。
- **locale/时区/uid**：日志中文乱码查 locale；容器里的 s6 以固定 uid 跑，搬出来后要用 `config/privilege` 声明的用户，别沿用容器 uid。
- **守护进程退出写回配置**：很多 daemon 退出时把内存配置写回 `settings.json`，改配置必须 `stop → 改文件 → start`，否则白改（transmission 实测如此）。
- **只放行 localhost 的 RPC/WebUI**：新版应用默认只允许本机访问，局域网访问会 403；白名单写具体 CIDR，`*` 常被当成非法值清掉。商店包不要写死某一个子网，用 `127.0.0.1,::1,192.168.0.0/16,172.16.0.0/12,10.0.0.0/8,100.64.0.0/10`。
- **许可证**：从镜像再分发二进制（尤其 GPL 项目）要随包提供许可声明与源码获取方式，商店审核会看；不要只搬二进制不提许可证。
- **版本号**：上游 tag 与 fpk `version` 分开，`changelog` 里注明「由 <镜像>:<tag> 提取」。同名同版本重复安装容易被 app-center 拒（参见 `references/case-transmission-4.1.4.md` 的 10030 记录）。

## 7. 真实案例

`references/case-transmission-4.1.4.md`：linuxserver/transmission:4.1.4（Alpine/musl/arm64）→ 飞牛 fpk 的完整过程，含依赖清单、`cmd/main` 片段、403 白名单坑、`install-fpk` 带参 10030 结论。
