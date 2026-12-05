# fnos-fnpack

飞牛 fnOS `.fpk` 应用打包、签名与审查 Agent Skill（v1.6.0）。面向 Claude / DeepSeek Harness 等支持 SKILL.md 的 Agent，覆盖从模板生成、fnpack 构建/签名、结构预检、安全审查、设备安装验证到已有 `.fpk` 解包改造/重新签名的完整流程。

## 能力

- 静态/CGI 起手模板一键生成可安装应用
- `fnpack create` / `build` / `cert` 全命令速查与签名流程（含已有 `.fpk` 解包改名 / 重新签名）
- manifest、权限、资源、入口、图标、环境变量、生命周期脚本配置速查
- 开放 API、文件授权、ACL、路径安全、网关身份与 Token 安全边界
- 39 篇官方 Markdown 文档快照（2026-12-03 重抓）+ docs-index / FAQ / 更新日志
- 启发式结构预检与安全审查脚本（Python，兼容 3.7+）
- 对已有 `.fpk` 解包、改名/改配置、重新签名的实战流程
- 子技能 `docker-image-to-fpk`：从 Docker 镜像（Alpine/musl 或 Debian/glibc）提取二进制与依赖库，重打成 fpk（含提取脚本与 transmission 4.1.4 实测案例）

## 目录结构

```
SKILL.md                    技能主文档（按需加载，含 19 个章节）
subskills/
  docker-image-to-fpk/      子技能：Docker 镜像 → fpk（SKILL.md + scripts/extract_from_image.sh + 实测案例）
scripts/
  check_fpk_project.py      结构预检（只读，build 前先跑）
  validate_fnos_security.py 安全启发式审查（--json 可选）
  make_static_cgi_app.py    静态/CGI 起手模板生成器
  fnpack                    可选包装器（支持 FNPACK_BIN / FNPACK_CONFIG_HOME）
references/                 39 篇官方 Markdown 快照（.md）+ 整合开发/审查/测试/上架资料
templates/
  static-cgi/               本地实测的静态/CGI 应用模板
  workbuddy/                manifest/权限/入口/生命周期/开放 API 等工程模板
```

## 用法

把本目录放到 Agent 的 skills 目录（目录名即技能名 `fnos-fnpack`），Agent 会根据 SKILL.md 的 description 自动触发。

本机快速体验（先安装 fnpack，见 https://developer.fnnas.com/docs/cli/fnpack/ ）：

```bash
SKILL_DIR="$(pwd)"
python3 "$SKILL_DIR/scripts/make_static_cgi_app.py" HelloFnos ./HelloFnos --display-name "Hello fnOS"
python3 "$SKILL_DIR/scripts/check_fpk_project.py" ./HelloFnos
python3 "$SKILL_DIR/scripts/validate_fnos_security.py" ./HelloFnos
(cd HelloFnos && fnpack build --nosign)   # 本地自测包；正式包需先导入开发者证书
```

若 `~/.config` 只读或 fnpack 不在 PATH，可用包装器：

```bash
FNPACK_BIN=/path/to/fnpack FNPACK_CONFIG_HOME=/path/to/writable/config \
  "$SKILL_DIR/scripts/fnpack" cert status
```

## 许可

MIT，见 [LICENSE](LICENSE)。全部文档为对飞牛官方公开文档的学习整理与工程经验提炼，具体字段与接口请以官方文档和本机 `--help` 为准。
