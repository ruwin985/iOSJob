"""iOS 岗位识别与字段归一化。"""
import re

import config

_NEG = [k.lower() for k in config.IOS_NEGATIVE]
_REGION = [k.lower() for k in config.REGION_KEYWORDS]

# 拉丁关键词用单词边界匹配，避免 ios/app 误命中 application、various 等子串
# 含 "app"（iOS 相关：App/操作系统方向等），但靠边界规则排除 application 等
_LATIN = {"ios", "objective-c", "objective c", "swift", "swiftui", "app开发", "app"}
_LATIN_RE = {k: re.compile(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])")
             for k in _LATIN}
# 中文关键词直接子串匹配
_CJK = [k.lower() for k in config.IOS_KEYWORDS if k.lower() not in _LATIN]


def _hits(text):
    out = []
    for k, rx in _LATIN_RE.items():
        if rx.search(text):
            out.append(k)
    out += [k for k in _CJK if k in text]
    return out


def match_ios(title="", jd_text=""):
    """返回 (is_ios, match_reason)。标题命中权重高于 JD。"""
    title_l = (title or "").lower()
    jd_l = (jd_text or "").lower()

    if any(n in (title_l + " " + jd_l) for n in _NEG):
        return False, None

    hits = _hits(title_l)
    where = "标题"
    if not hits:
        hits = _hits(jd_l)
        where = "JD"
    if not hits:
        return False, None
    return True, f"{where}命中: {', '.join(hits)}"


def in_beijing(location="", jd_text=""):
    """工作地点是否北京（用于过滤；地点缺失时返回 None 表示未知）。"""
    blob = (location or "").lower() + " " + (jd_text or "").lower()
    if not blob.strip():
        return None
    return any(r in blob for r in _REGION)
