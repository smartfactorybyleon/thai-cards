# -*- coding: utf-8 -*-
"""把 library.json + audio/lib/*.mp3 打包成可直接部署的静态站点。"""
import json, os, re, shutil, sys
from mutagen.mp3 import MP3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from gen_audio import key, OUT

LIB = os.path.join(ROOT, "build", "library.json")
SITE = os.environ.get("SITE_DIR") or os.path.join(ROOT, "site")
TH = "\U0001F1F9\U0001F1ED"

CATS = {
    "01": "问候寒暄", "02": "礼貌 · 感谢 · 道歉", "03": "家庭与亲戚", "04": "朋友社交与约会",
    "05": "身体与健康", "06": "工作与职场", "07": "饮食与点菜", "08": "水果蔬菜与买菜",
    "09": "购物与消费", "10": "交通与出行", "11": "住房与租房", "12": "时间与日期",
    "13": "数字 · 量词 · 约数", "14": "钱与银行金融", "15": "天气与自然", "16": "情绪与性格",
    "17": "想法与判断", "18": "手机与网络", "19": "节日文化与寺庙", "20": "教育学习",
    "21": "运动健身娱乐", "22": "旅游观光", "23": "急救与安全", "24": "法律与行政证件",
    "25": "宠物与育儿", "26": "家务与日常起居", "27": "外貌与穿着", "28": "美妆美发按摩",
    "29": "音乐影视与游戏", "30": "恋爱与感情", "31": "拒绝与委婉", "32": "俗语与习语",
    "33": "网络用语与缩写", "34": "跟泰国人打交道", "35": "看病看医生细节", "36": "餐厅与服务用语",
    "37": "夜市与街边摊", "38": "银行邮局政府窗口", "39": "邻里与物业", "40": "婚礼葬礼佛事",
    "41": "电视广播促销", "42": "交通标牌与通知", "43": "泰国小吃饮品", "44": "医院科室与药品",
    "45": "职场人情世故", "46": "电话 · 短信 · 外卖", "47": "酒店民宿", "48": "家长与学校",
    "49": "搭讪破冰与聊天", "50": "泰国地名与游客用词",
}


SKIP_MISSING = os.environ.get("SKIP_MISSING", "0") == "1"

# 音频文件约 160MB，不进 GitHub Pages 构建；页面直接指向仓库里的原始文件（CI 发布时设置）。
AUDIO_BASE = os.environ.get("AUDIO_BASE", "")


def audio_url(name):
    if not name:
        return ""
    return AUDIO_BASE + name if AUDIO_BASE else name


def _strip_marks(t):
    return re.sub(r"[\u0300-\u036f]", "", t)

def build_readtime(rows):
    """把每例句拆成词块，供网页做逐词/连读跟读。
       泰文一律原样取自库内文本；块上的罗马音只取「整词查得到」的转写，查不到就留空，
       不用整句转写硬切，避免出现对不上的读音。"""
    try:
        from pythainlp.tokenize import word_tokenize
    except Exception:
        word_tokenize = None
    words = {}
    for r in rows:
        words.setdefault(r["t"], r)
    # 全库词条 + 例句中出现过的词，都参与块级查找
    for r in rows:
        if word_tokenize:
            for t in word_tokenize(r.get("e") or "", engine="newmm"):
                if t.strip() and t not in words:
                    words[t] = None
    out = []
    for r in rows:
        sent = r.get("e") or r["t"]
        toks = word_tokenize(sent, engine="newmm") if word_tokenize else sent.split()
        toks = [t for t in toks if t.strip()]
        syls = [x for x in re.split(r"[\-\s]+", r.get("r", "")) if x]
        n = max(1, len(toks))
        blk, py = [], []
        for i, t in enumerate(toks):
            hit = words.get(t)
            ro = hit["r"].strip() if hit else ""
            zh = re.sub(r"（.*?）", "", hit["z"]).strip() if hit else ""
            blk.append({"t": t, "r": ro, "z": zh})
            py.append(ro or _strip_marks(t))
        out.append({"t": r["t"], "e": sent, "ez": r.get("ez", ""), "z": r.get("z", ""),
                    "blk": blk, "py": r.get("r", ""), "a": r.get("a", ""), "b": r.get("b", ""),
                    "c": r.get("c", "")})
    return out

def resolve(name):
    """音频可能在 audio/lib（gen_audio 的输出）或仓库里的 audio/ 根目录。"""
    for d in (OUT, os.path.join(ROOT, "audio")):
        p = os.path.join(d, name)
        if os.path.exists(p) and os.path.getsize(p) > 500:
            return p
    return os.path.join(OUT, name)

def build():
    rows = json.load(open(LIB, encoding="utf-8"))
    # SITE_AUDIO_LINK=1：音频不复制，site/audio 直接软链到仓库 audio/（GitHub Pages 发布用，仓库只存一份音频）
    link_audio = os.environ.get("SITE_AUDIO_LINK") == "1"
    if link_audio:
        os.makedirs(SITE, exist_ok=True)
        if os.path.islink(f"{SITE}/audio"):
            os.unlink(f"{SITE}/audio")
        elif os.path.isdir(f"{SITE}/audio"):
            shutil.rmtree(f"{SITE}/audio")
        os.symlink("../audio", f"{SITE}/audio")
        open(f"{SITE}/.nojekyll", "w").close()
    else:
        os.makedirs(f"{SITE}/audio", exist_ok=True)
    entries, missing = [], 0
    for r in rows:
        a1 = resolve(key(r["t"]) + ".mp3")
        a2 = resolve(key(r["e"]) + ".mp3")
        ok1 = os.path.exists(a1)
        ok2 = os.path.exists(a2)
        if not ok1:
            missing += 1
            if SKIP_MISSING:
                continue
            entries.append({"c": r["c"], "t": r["t"], "r": r["r"], "z": r["z"],
                            "e": r["e"], "ez": r["ez"], "a": "", "b": ""})
            continue
        # 跨域很常见，直接复制，站点独立
        name1 = key(r["t"]) + ".mp3"
        dst1 = f"{SITE}/audio/{name1}"
        if not link_audio and not os.path.exists(dst1):
            shutil.copyfile(a1, dst1)
        name2 = ""
        if ok2:
            name2 = key(r["e"]) + ".mp3"
            dst2 = f"{SITE}/audio/{name2}"
            if not link_audio and not os.path.exists(dst2):
                shutil.copyfile(a2, dst2)
        entries.append({
            "c": r["c"], "t": r["t"], "r": r["r"], "z": r["z"],
            "e": r["e"], "ez": r["ez"], "a": audio_url(name1), "b": audio_url(name2),
        })
    print("entries", len(entries), "missing audio", missing)
    present = sorted({e["c"] for e in entries})
    cats = [{"k": k, "n": CATS.get(k, k), "c": sum(1 for e in entries if e["c"] == k)} for k in present]
    data = {"v": "2026-12-04", "cats": cats, "items": entries}
    js = "window.THAI_DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";"
    open(f"{SITE}/data.js", "w", encoding="utf-8").write(js)
    rt = build_readtime(entries)
    with open(f"{SITE}/readtime.js", "w", encoding="utf-8") as f:
        f.write("window.READTIME=" + json.dumps(rt, ensure_ascii=False, separators=(",", ":")) + ";")
    print("readtime sentences", len(rt))
    tpl = open(os.path.join(ROOT, "build", "index.tpl.html"), encoding="utf-8").read()
    n_total = len(entries)
    n_words = sum(1 for e in entries if " " not in e["t"] or len(e["t"]) <= 6)
    html = (tpl.replace("__N__", str(n_total))
               .replace("__NCAT__", str(len(cats)))
               .replace("__VER__", data["v"])
               .replace("__AUDIO_BASE__", json.dumps(AUDIO_BASE)))
    open(f"{SITE}/index.html", "w", encoding="utf-8").write(html)
    # 卡片学习页：竖向滑动卡片，一条一屏
    ctpl = open(os.path.join(ROOT, "build", "cards.tpl.html"), encoding="utf-8").read()
    chtml = ctpl.replace("__N__", str(len(entries))).replace("__NCAT__", str(len(cats))).replace("__VER__", data["v"])
    open(f"{SITE}/cards.html", "w", encoding="utf-8").write(chtml)
    # 词素页：高频构词成分 + 它们在词库里的词
    import morphemes as _mp
    _mp.build("write")
    mtpl = open(os.path.join(ROOT, "build", "morphemes.tpl.html"), encoding="utf-8").read()
    open(f"{SITE}/morphemes.html", "w", encoding="utf-8").write(mtpl.replace("__VER__", data["v"]).replace("__N__", str(len(_mp.rows()))))
    print("site files:", "linked" if link_audio else len(os.listdir(f"{SITE}/audio")), "audio")


if __name__ == "__main__":
    build()
