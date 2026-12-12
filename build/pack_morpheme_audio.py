# -*- coding: utf-8 -*-
"""发布前补齐派生词的音频：词素页的派生词大多不是独立词条，页面用文件哈希去找它的音频，
这里把库内所有唯一词/例句的音频按同名铺进 site/audio/（CI 用，仓库不重复存）。"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE_DIR") or os.path.join(ROOT, "site")
sys.path.insert(0, ROOT)
from gen_audio import key

SRC = os.path.join(ROOT, "audio")
DST = os.path.join(SITE, "audio")
if os.path.islink(DST):
    os.unlink(DST)
os.makedirs(DST, exist_ok=True)
rows = json.load(open(os.path.join(ROOT, "build", "library.json"), encoding="utf-8"))
n = 0
for r in rows:
    for txt in (r["t"], r["e"]):
        if not txt:
            continue
        name = key(txt) + ".mp3"
        src = os.path.join(SRC, name)
        if os.path.exists(src) and os.path.getsize(src) > 3000:
            dst = os.path.join(DST, name)
            if not os.path.exists(dst):
                shutil.copyfile(src, dst)
            n += 1
print("morpheme audio:", n)
