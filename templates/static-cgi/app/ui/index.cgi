#!/bin/bash
# fnOS index.cgi 静态文件服务（最小实现，零外部依赖）
#
# 部署位置：app/ui/index.cgi
# 静态文件位置：app/www/  →  安装后 <target>/www/
# 入口 url：/cgi/ThirdParty/{appname}/index.cgi/
#
# 路径解析：CGI 环境里 TRIM_* 变量不保证存在，所以优先用脚本自身位置反推
# （index.cgi 在 <target>/ui/ 下，静态文件在 <target>/www/）。

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -d "${SELF_DIR}/../www" ]; then
  BASE_PATH="$(cd "${SELF_DIR}/.." && pwd)/www"
elif [ -n "$TRIM_APPDEST" ]; then
  BASE_PATH="${TRIM_APPDEST}/www"
else
  BASE_PATH="/var/apps/${TRIM_APPNAME}/target/www"
fi

URI_NO_QUERY="${REQUEST_URI%%\?*}"

REL_PATH="/"
case "$URI_NO_QUERY" in
  *index.cgi*) REL_PATH="${URI_NO_QUERY#*index.cgi}" ;;
esac
[ -z "$REL_PATH" ] && REL_PATH="/"
[ "$REL_PATH" = "/" ] && REL_PATH="/index.html"

BASE_PATH="$(realpath -m -- "$BASE_PATH")"
CANDIDATE="${BASE_PATH}${REL_PATH}"
TARGET_FILE="$(realpath -m -- "$CANDIDATE")"

# 路径安全：规范化后必须仍位于授权根目录内；仅检查 '..' 不足以防符号链接逃逸
case "$TARGET_FILE" in
  "$BASE_PATH"|"$BASE_PATH"/*) ;;
  *)
    echo "Status: 400 Bad Request"
    echo "Content-Type: text/plain; charset=utf-8"
    echo ""
    echo "Bad Request"
    exit 0
    ;;
esac

if [ ! -f "$TARGET_FILE" ]; then
  echo "Status: 404 Not Found"
  echo "Content-Type: text/plain; charset=utf-8"
  echo ""
  echo "404 Not Found"
  exit 0
fi

case "${TARGET_FILE##*.}" in
  html|htm) mime="text/html; charset=utf-8" ;;
  css)      mime="text/css; charset=utf-8" ;;
  js)       mime="application/javascript; charset=utf-8" ;;
  json)     mime="application/json; charset=utf-8" ;;
  png)      mime="image/png" ;;
  jpg|jpeg) mime="image/jpeg" ;;
  svg)      mime="image/svg+xml" ;;
  *)        mime="application/octet-stream" ;;
esac

echo "Content-Type: $mime"
echo ""
cat "$TARGET_FILE"
