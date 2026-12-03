#!/usr/bin/env python3
"""fnOS 应用包本地预检：扫描项目目录，报告 fnpack build 前常见错误。

用法：python3 check_fpk_project.py <项目目录>
只读，不修改文件。退出码：0=全部通过，1=有 ERROR，2=用法/目录错误。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ERRORS: list[str] = []
WARNINGS: list[str] = []


def err(msg: str) -> None:
    ERRORS.append(msg)


def warn(msg: str) -> None:
    WARNINGS.append(msg)


def parse_manifest(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            warn(f"manifest 行无法解析（无 =）：{line!r}")
            continue
        k, v = line.split("=", 1)
        result[k.strip()] = v.strip().strip('"').strip("'")
    return result


def check_json(path: Path, label: str) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        err(f"{label} 不是合法 JSON：{exc}")
        return None
    if not isinstance(data, dict):
        err(f"{label} 顶层必须是 JSON object")
        return None
    return data


def main() -> int:
    if len(sys.argv) != 2:
        print("用法: check_fpk_project.py <项目目录>", file=sys.stderr)
        return 2
    root = Path(sys.argv[1]).expanduser().resolve()
    if not root.is_dir():
        print(f"目录不存在: {root}", file=sys.stderr)
        return 2
    print(f"检查项目: {root}")

    # 1) 必需文件/目录
    required_files = ["manifest", "config/privilege", "config/resource", "ICON.PNG", "ICON_256.PNG"]
    required_dirs = ["app", "cmd", "config"]
    for rel in required_files:
        if not (root / rel).is_file():
            err(f"缺少文件: {rel}")
    for rel in required_dirs:
        if not (root / rel).is_dir():
            err(f"缺少目录: {rel}")
    # wizard/ 是可选目录（只有需要安装向导时才有），fnpack build 不要求
    if not (root / "wizard").is_dir():
        warn("没有 wizard/ 目录（可选；需要安装向导表单时才创建）")

    mf: dict[str, str] = {}
    if (root / "manifest").is_file():
        mf = parse_manifest(root / "manifest")
        for key in ("appname", "version", "display_name", "desc", "source"):
            if not mf.get(key):
                err(f"manifest 缺少必要字段: {key}")
        if mf.get("source") not in (None, "thirdparty", "official"):
            warn(f"manifest.source={mf['source']!r}，第三方应用通常应为 thirdparty")
        if mf.get("platform") not in ("x86", "arm", "all", None):
            err(f"manifest.platform 非法: {mf.get('platform')!r}（应为 x86/arm/all）")
        if "platform" not in mf:
            warn("manifest 未声明 platform")
        # desktop_uidir 与 UI 目录
        uidir = mf.get("desktop_uidir", "ui")
        ui_root = root / "app" / uidir
        if not ui_root.is_dir():
            err(f"声明了 desktop_uidir={uidir}，但 app/{uidir}/ 不存在")
        launch = mf.get("desktop_applaunchname")
        has_entry_port = False
        if launch and (ui_root / "config").is_file():
            try:
                ui_cfg = json.loads((ui_root / "config").read_text(encoding="utf-8"))
                entries = ui_cfg.get(".url", {}) if isinstance(ui_cfg, dict) else {}
                if launch not in entries:
                    err(f"desktop_applaunchname={launch} 未在 app/{uidir}/config 的 .url 中定义")
                else:
                    entry = entries[launch]
                    if not isinstance(entry, dict):
                        err(f"入口 {launch} 配置必须是 object")
                    else:
                        if entry.get("port") or entry.get("gatewayPrefix"):
                            has_entry_port = True
                        gateway = bool(entry.get("gatewayPrefix") or entry.get("gatewaySocket"))
                        if entry.get("type") == "iframe" and not gateway and not entry.get("port") and not str(entry.get("url", "")).startswith("/cgi/"):
                            warn(f"入口 {launch} 是 iframe 但既无 port/gateway 也非 cgi URL")
                        # 图标占位符检查
                        icon = str(entry.get("icon", ""))
                        if "{0}" in icon:
                            for size in (64, 256):
                                name = icon.replace("{0}", str(size))
                                if not (ui_root / name).is_file():
                                    err(f"入口图标缺失: app/{uidir}/{name}")
            except json.JSONDecodeError as exc:
                err(f"app/{uidir}/config 不是合法 JSON：{exc}")
        # service_port vs 入口 port
        service_port = mf.get("service_port")
        if not service_port and mf.get("checkport", "true") == "true" and mf.get("ctl_stop", "true") == "true" and not has_entry_port:
            warn("未声明 service_port，且入口也未配置 port/gatewayPrefix（入口用向导变量 ${wizard_port} 时属正常）")
        dep = mf.get("install_dep_apps")
        if dep:
            for item in dep.split(":"):
                if ">" in item and len(item.split(">")) != 2:
                    err(f"install_dep_apps 版本声明格式错误: {item}")

    # 2) config/privilege
    if (root / "config/privilege").is_file():
        priv = check_json(root / "config/privilege", "config/privilege")
        if priv is not None:
            run_as = (priv.get("defaults") or {}).get("run-as") if isinstance(priv.get("defaults"), dict) else None
            if run_as not in ("package", "root"):
                err(f"config/privilege defaults.run-as 应为 package 或 root，实际 {run_as!r}")
            if run_as == "root":
                warn("使用 root 运行：确认没有更窄方案；长期服务应降权到包用户")
            if run_as == "package" and priv.get("username") is None:
                warn("run-as=package 未指定 username，将由 appname 自动生成（可接受）")

    # 3) config/resource
    if (root / "config/resource").is_file():
        res = check_json(root / "config/resource", "config/resource")
        if res is not None:
            docker_projects = (res.get("docker-project") or {}).get("projects", [])
            if docker_projects:
                for p in docker_projects:
                    if not isinstance(p, dict) or not p.get("name"):
                        err("config/resource docker-project.projects[] 缺少 name")
                        continue
                    rel = p.get("path", "docker")
                    if not (root / "app" / rel / "docker-compose.yaml").is_file():
                        err(f"声明了 docker-project path={rel}，但 app/{rel}/docker-compose.yaml 不存在")
            shares = (res.get("data-share") or {}).get("shares", [])
            for s in shares:
                if not isinstance(s, dict) or not s.get("name"):
                    err("config/resource data-share.shares[] 缺少 name")

    # 4) cmd 脚本可执行位
    cmd = root / "cmd"
    if cmd.is_dir():
        main_script = cmd / "main"
        if main_script.is_file() and not os.access(main_script, os.X_OK):
            warn("cmd/main 没有可执行位（fnpack 通常会处理，设备上手动测试需 chmod +x）")
        text = main_script.read_text(encoding="utf-8", errors="replace") if main_script.is_file() else ""
        if text and not re.search(r"\bstatus\b", text):
            warn("cmd/main 中未发现 status 分支，应用中心可能无法判断运行状态")
        if "TRIM_TEMP_LOGFILE" not in text and "exit 1" in text:
            warn("cmd/main 失败时未向 TRIM_TEMP_LOGFILE 写入用户可见错误")

    # 5) 图标尺寸/大小
    for name, expect in (("ICON.PNG", 64), ("ICON_256.PNG", 256)):
        p = root / name
        if p.is_file() and p.stat().st_size > 1024 * 1024:
            err(f"{name} 超过 1024 KB")
        # 不强制解析尺寸，避免引入依赖；给出提示
        if p.is_file():
            warn(f"请人工确认 {name} 是 {expect}x{expect}、正方形、sRGB、圆角风格")

    print()
    for w in WARNINGS:
        print(f"[WARN]  {w}")
    for e in ERRORS:
        print(f"[ERROR] {e}")
    print(f"\n汇总: {len(ERRORS)} error(s), {len(WARNINGS)} warning(s)")
    return 1 if ERRORS else 0


if __name__ == "__main__":
    raise SystemExit(main())
