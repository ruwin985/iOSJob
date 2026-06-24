"""定位单位招聘页：渲染官网首页 → 按关键词在链接中挑选招聘入口 → 识别 ATS。"""
from urllib.parse import urlparse

from discovery import detect_ats

# 招聘入口关键词 → 优先级分值（越大越像“招聘”入口）
KEYWORD_SCORE = [
    (("社会招聘", "校园招聘", "招贤纳士", "诚聘", "招聘信息"), 10),
    (("招聘", "应聘", "加入我们", "人才招聘"), 8),
    (("recruit", "careers", "career", "join", "jobs"), 7),
    (("人才发展", "人才", "人力资源", "hr"), 4),
]
# 明显非招聘的噪声词（命中则排除）
NEG = ("人才培养", "人才强企", "人才理念", "新闻", "党建")


def _root_domain(host):
    """取主域（末两段，如 spacechina.com）。"""
    parts = (host or "").split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def _score(text, href):
    blob = (text + " " + href).lower()
    if any(n in text for n in NEG):
        return 0
    for kws, sc in KEYWORD_SCORE:
        if any(k.lower() in blob for k in kws):
            return sc
    return 0


def find(official_url, render):
    """render: browser_util 的 render 函数。返回 (career_url, ats_type) 或 (None, None)。"""
    page = render(official_url)
    if not page:
        return None, None

    home_host = (urlparse(official_url).hostname or "").lower()
    home_root = _root_domain(home_host)
    best = None
    best_score = 0
    for text, href in page["links"]:
        if not text:
            continue
        sc = _score(text, href)
        if sc == 0:
            continue
        host = (urlparse(href).hostname or "").lower()
        same_site = _root_domain(host) == home_root
        if not same_site:
            # 外部链接：仅当指向已知 ATS 才采纳（强加权），否则视为友链/政府站，跳过
            if detect_ats.by_url(href):
                sc += 20
            else:
                continue
        if sc > best_score:
            best_score, best = sc, href

    if not best:
        # 首页即可能已是 ATS 托管
        ats = detect_ats.detect(official_url, page["html"], page["links"], page["frames"])
        return None, ats

    ats = detect_ats.by_url(best)
    if not ats:
        # 进入招聘页再判定 ATS（常见招聘页嵌 ATS iframe）
        cp = render(best)
        if cp:
            ats = detect_ats.detect(best, cp["html"], cp["links"], cp["frames"])
    return best, ats
