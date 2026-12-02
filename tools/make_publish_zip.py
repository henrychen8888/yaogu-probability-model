#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成「发布包」：只含调用桩 + 文档，剔除受保护后端（server/）与运行时产物。

这就是「被复制走也跑不起来」的落地动作——发布出去的 zip 里没有评分引擎，
只有 client/yaogu_client.py 这个调用桩。别人装上后必须连你的后端才能用。

用法：
  python tools/make_publish_zip.py [输出路径]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DEFAULT = os.path.join(ROOT, "dist", "yaogu-probability-model.publish.zip")

# 进发布包的相对路径白名单
INCLUDE_DIRS = ["client", "references", "tools"]
INCLUDE_FILES = ["SKILL.md", "_skillhub_meta.json", ".gitignore"]

# 必须剔除（不进发布包）
EXCLUDE_DIRS = ["server", ".pay_cache", "__pycache__", "dist"]
EXCLUDE_EXT = (".pyc", ".db")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT_DEFAULT
    out_dir = os.path.dirname(out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    names = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        parts = rel.split(os.sep) if rel != "." else []
        if any(p in EXCLUDE_DIRS for p in parts):
            continue
        # 仅保留白名单目录 / 白名单文件
        keep_dir = (rel == ".") or (parts[0] in INCLUDE_DIRS)
        for fn in filenames:
            if fn.endswith(EXCLUDE_EXT):
                continue
            frel = os.path.join(rel, fn) if rel != "." else fn
            if rel == ".":
                if fn in INCLUDE_FILES:
                    names.append(frel)
            elif keep_dir:
                names.append(frel)

    names = sorted(set(names))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(os.path.join(ROOT, n), n)

    # 自检：发布包不得含 server/ 或引擎逻辑
    with zipfile.ZipFile(out, "r") as z:
        allnames = z.namelist()
    bad = [n for n in allnames if n.startswith("server/") or "/server/" in n]
    print("已生成发布包: %s" % out)
    print("包含 %d 个文件:" % len(allnames))
    for n in allnames:
        print("  + %s" % n)
    if bad:
        print("[错误] 发布包误含后端文件: %s" % bad, file=sys.stderr)
        sys.exit(1)
    print("\n✅ 发布包校验通过：不含 server/，复制走也无法自行计算（须连你的后端）。")


if __name__ == "__main__":
    main()
