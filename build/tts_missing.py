# -*- coding: utf-8 -*-
"""给「缺音频」的库内词条补录音频。

Edge TTS 的泰语女声（th-TH-PremwadeeNeural）对单个词（无空格）几乎都能正常合成，
只是服务端内容过滤会随机拒绝一部分：这里自动重试几次，仍失败的单独列出。

用法：
  python build/tts_missing.py            # 只统计缺哪些
  python build/tts_missing.py --write    # 补齐到 audio/（已存在的不覆盖）
"""
import asyncio, json, os, re, sys
import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from gen_audio import key

VOICE = "th-TH-PremwadeeNeural"
RATE = "-10%"
AUDIO = os.path.join(ROOT, "audio")
LIB = os.path.join(ROOT, "build", "library.json")


def have(name):
    p = os.path.join(AUDIO, name)
    return os.path.exists(p) and os.path.getsize(p) > 3000


def missing():
    rows = json.load(open(LIB, encoding="utf-8"))
    out, seen = [], set()
    for r in rows:
        for fld in ("t", "e"):
            txt = r.get(fld) or ""
            if not txt or " " in txt.strip():          # 长句交给原来的音色，这里只补不重复的词
                continue
            name = key(txt) + ".mp3"
            if name in seen or have(name):
                continue
            seen.add(name)
            out.append((txt, name))
    return out


async def synth(text, name, tries=4):
    p = os.path.join(AUDIO, name)
    for i in range(tries):
        try:
            await edge_tts.Communicate(text, VOICE, rate=RATE).save(p)
            if os.path.getsize(p) > 3000:
                return True
        except Exception:
            pass
        await asyncio.sleep(0.8 + i * 1.2)
    if os.path.exists(p) and os.path.getsize(p) <= 3000:
        os.remove(p)
    return False


async def main(write=False):
    todo = missing()
    print("缺少音频的词条:", len(todo))
    if not write:
        for t, n in todo[:30]:
            print(" ", t)
        return
    sem = asyncio.Semaphore(8)
    ok = 0
    async def job(t, n):
        nonlocal ok
        async with sem:
            good = await synth(t, n)
            if good:
                ok += 1
    await asyncio.gather(*[job(t, n) for t, n in todo])
    print("已补:", ok, "/", len(todo))


if __name__ == "__main__":
    asyncio.run(main("--write" in sys.argv))
