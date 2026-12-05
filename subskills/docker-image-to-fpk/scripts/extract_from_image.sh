#!/bin/bash
# 从 Docker 镜像提取二进制及其共享库依赖（不运行容器），用于重打包成 fnOS fpk。
#
# 用法:
#   ./extract_from_image.sh <image> <outdir> <容器内可执行文件路径> [更多路径...]
#   PLATFORM=linux/amd64 ./extract_from_image.sh img ./build /usr/bin/app
#
# 产物:
#   <outdir>/bin/<name>            指定的可执行文件
#   <outdir>/lib/<soname 软链 + 实体文件>
#   <outdir>/lib/ld-musl-*.so.1    仅 musl 镜像（路线 A 的加载器）
#   <outdir>/lib/ossl-modules/*    镜像里有 OpenSSL 3 provider 时
#
# 说明: 只做文件搬运与依赖解析，不执行镜像里的业务进程；
#       依赖用镜像自带的 ldd / loader --list 解析，避免宿主 glibc 的 ldd 误判 musl 二进制。
set -uo pipefail

IMG=${1:?用法: $0 <image> <outdir> <path-in-container> [more...]}
OUT=${2:?缺少 outdir}
shift 2
[ "$#" -ge 1 ] || { echo "至少给一个容器内可执行文件路径" >&2; exit 1; }

command -v docker >/dev/null || { echo "需要 docker CLI（无 docker 见 SKILL.md 的 crane/skopeo 回退）" >&2; exit 1; }
mkdir -p "$OUT/bin" "$OUT/lib"

PLATFORM=${PLATFORM:-}
create_args=()
[ -n "$PLATFORM" ] && create_args=(--platform "$PLATFORM")
CID=$(docker create "${create_args[@]}" "$IMG") || { echo "docker create 失败: $IMG" >&2; exit 1; }
trap 'docker rm -f "$CID" >/dev/null 2>&1' EXIT

# 1) 拷可执行文件
bins=()
for p in "$@"; do
  n=$(basename "$p")
  if docker cp "$CID:$p" "$OUT/bin/$n" >/dev/null 2>&1; then
    chmod +x "$OUT/bin/$n" 2>/dev/null
    bins+=("$p")
    echo "[bin] $p -> bin/$n"
  else
    echo "[warn] 镜像内不存在: $p" >&2
  fi
done
[ "${#bins[@]}" -gt 0 ] || { echo "没有取到任何二进制，检查路径是否正确" >&2; exit 1; }

# 2) 找动态加载器（musl 与 glibc 都要，用于判断路线）
LOADERS=$(docker run --rm --entrypoint /bin/sh "$IMG" -c 'ls -1 /lib/ld-musl-*.so.1 /lib64/ld-linux-*.so.* /lib/ld-linux-*.so.* 2>/dev/null' || true)
if echo "$LOADERS" | grep -q 'ld-musl'; then
  ROUTE=musl
  for l in $LOADERS; do
    case "$l" in
      *ld-musl*) docker cp "$CID:$l" "$OUT/lib/$(basename "$l")" >/dev/null 2>&1 && echo "[loader] $l -> lib/$(basename "$l")" ;;
    esac
  done
else
  ROUTE=glibc
  echo "[info] glibc 镜像：用 patchelf --set-rpath '\$ORIGIN/../lib' 或运行期 LD_LIBRARY_PATH，不需要自带 loader"
fi

# 3) 依赖解析（在镜像内执行，ldd 与二进制同 libc）
dep_lines=$(docker run --rm --entrypoint /bin/sh "$IMG" -c "
  for b in $bins; do
    if command -v ldd >/dev/null 2>&1 && ldd \"\$b\" 2>/dev/null | grep '=>'; then :
    else
      for ld in /lib/ld-musl-*.so.1; do [ -x \"\$ld\" ] && \"\$ld\" --list \"\$b\" 2>/dev/null | grep '=>'; done
    fi
  done" 2>/dev/null || true)

copied=0
for dep in $(printf '%s\n' "$dep_lines" | awk -F'=>' '/=>[[:space:]]*[/]/{gsub(/[[:space:]]/,"",$2); print $2}' | grep '^/' | sed 's/(.*//' | sort -u); do
  real=$(docker run --rm --entrypoint /bin/sh "$IMG" -c "readlink -f '$dep'" 2>/dev/null | tr -d '\r\n')
  [ -n "$real" ] || real=$dep
  base=$(basename "$real")
  if [ ! -e "$OUT/lib/$base" ]; then
    docker cp "$CID:$real" "$OUT/lib/$base" >/dev/null 2>&1 && copied=$((copied+1))
  fi
  name=$(basename "$dep")
  if [ "$name" != "$base" ]; then ln -sf "$base" "$OUT/lib/$name"; fi
done
echo "[lib] 依赖实体文件 $copied 个，另建 soname 软链"

# 4) OpenSSL 3 provider（用到 TLS 时必需）
if docker run --rm --entrypoint /bin/sh "$IMG" -c 'test -d /usr/lib/*/ossl-modules || test -d /usr/lib/ossl-modules' >/dev/null 2>&1; then
  mod=$(docker run --rm --entrypoint /bin/sh "$IMG" -c 'ls -d /usr/lib/*/ossl-modules /usr/lib/ossl-modules 2>/dev/null | head -1')
  mkdir -p "$OUT/lib/ossl-modules"
  docker cp "$CID:$mod/." "$OUT/lib/ossl-modules/" >/dev/null 2>&1 && echo "[openssl] $mod -> lib/ossl-modules/（启动时 export OPENSSL_MODULES=\$APP/lib/ossl-modules）"
fi

echo
echo "==== 下一步 ===="
if [ "$ROUTE" = musl ]; then
  echo "路线 A（musl）：用自带 loader 验证，不改二进制"
  echo "  $OUT/lib/ld-musl-*.so.1 --library-path $OUT/lib $OUT/bin/$(basename "${bins[0]}") --version"
else
  echo "路线 B（glibc）："
  echo "  patchelf --set-rpath '\$ORIGIN/../lib' $OUT/bin/$(basename "${bins[0]}")"
fi
echo "再按 SKILL.md §4 组装 fpk：保留 app/lib 的 soname 软链，改 cmd/main 启动行。"
