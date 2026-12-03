#!/usr/bin/env python3
"""用本地模板生成一个 fnOS 静态 / index.cgi 应用项目。

不依赖 fnpack create（fnpack 的 native 模板是带后端的空壳，做纯静态页反而要删一堆东西）。
本脚本直接铺 templates/static-cgi 并渲染 __APPNAME__ / __DISPLAY_NAME__ / __MAINTAINER__。

用法：
    python3 make_static_cgi_app.py <appname> <目标目录> [--display-name 名称] [--maintainer 你]

例：
    python3 make_static_cgi_app.py HelloFnos ~/work/HelloFnos --display-name "Hello 飞牛"

产出后：
    cd <目标目录> && fnpack build
    python3 ../scripts/check_fpk_project.py .
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "static-cgi"
TEXT_SUFFIXES = {".cgi", ".html", ".config", ".json", ""}
TEXT_NAMES = {"manifest", "main", "privilege", "resource", "config"}


def render(path: Path, mapping: dict[str, str]) -> None:
    if path.suffix not in TEXT_SUFFIXES and path.name not in TEXT_NAMES:
        return
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return
    new = text
    for k, v in mapping.items():
        new = new.replace(k, v)
    if new != text:
        path.write_text(new, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("appname", help="应用唯一 ID，仅字母数字下划线，如 HelloFnos")
    ap.add_argument("dest", help="目标目录（不存在则创建，已存在且非空则拒绝）")
    ap.add_argument("--display-name", default=None, help="桌面显示名，默认同 appname")
    ap.add_argument("--maintainer", default="Example Team", help="maintainer/distributor")
    args = ap.parse_args()

    appname = args.appname
    if not appname.replace("_", "").isalnum():
        print("appname 只允许字母、数字、下划线", file=sys.stderr)
        return 2

    dest = Path(args.dest).expanduser().resolve()
    if dest.exists() and any(dest.iterdir()):
        print(f"目标目录非空，已拒绝：{dest}", file=sys.stderr)
        return 2

    if not TEMPLATE.is_dir():
        print(f"模板目录缺失：{TEMPLATE}", file=sys.stderr)
        return 2

    # 兼容 py3.7（本机默认 python3=3.7.3 无 dirs_exist_ok）：
    # 前面已确认 dest 不存在或为空，存在则移除空目录后整棵复制。
    if dest.exists():
        try:
            dest.rmdir()
        except OSError:
            pass
    shutil.copytree(TEMPLATE, dest)

    mapping = {
        "__APPNAME__": appname,
        "__DISPLAY_NAME__": args.display_name or appname,
        "__MAINTAINER__": args.maintainer,
    }
    for p in dest.rglob("*"):
        if p.is_file():
            render(p, mapping)

    # cmd/* 与 index.cgi 需要可执行位（fnpack 打包时通常也会处理，但本地手测必须能跑）
    for p in list((dest / "cmd").glob("*")) + [dest / "app" / "ui" / "index.cgi"]:
        if p.is_file():
            p.chmod(p.stat().st_mode | 0o111)

    print(f"已生成：{dest}")
    print("下一步：")
    print(f"  cd {dest} && fnpack build")
    print(f"  python3 {Path(__file__).parent / 'check_fpk_project.py'} {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
