# -*- coding: utf-8 -*-
"""发布前把仓库 audio/ 按文件名铺进 site/audio/（CI 用；本地构建时由 make_site.py 直接复制）。"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE_DIR") or os.path.join(ROOT, "site")
SRC = os.path.join(ROOT, "audio")
DST = os.path.join(SITE, "audio")

if os.path.islink(DST):
    os.unlink(DST)
os.makedirs(DST, exist_ok=True)
n = 0
for name in os.listdir(SRC):
    if name.endswith(".mp3") and os.path.getsize(os.path.join(SRC, name)) > 500:
        shutil.copyfile(os.path.join(SRC, name), os.path.join(DST, name))
        n += 1
print("audio files:", n)
