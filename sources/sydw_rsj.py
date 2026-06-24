"""从北京市人社局「事业单位公开招聘」公告列表抓取正在招聘的事业单位。

列表：https://rsj.beijing.gov.cn/xxgk/gkzp/  （index.html / index_1..N.html，共 ~73 页）
从每条公告标题提取单位名（截到年份/“公开招聘”之前），作为真实、在招的事业单位名单。
这是对人工种子(sydw_beijing)的动态扩充来源。
"""
import re
import time
from urllib.parse import urljoin

from parsel import Selector

import config
from crawlers import http_util

BASE = "https://rsj.beijing.gov.cn/xxgk/gkzp/"
SOURCE_NAME = "北京人社局招聘公告"

# 标题 -> 单位名：截断到年份或招聘关键词之前
_CUT = re.compile(r"20\d{2}\s*年?|第[一二三四五六七八九十\d]+[批次]|公开招聘|招聘|公告|简章")
_TRAIL = re.compile(r"(工作人员|专业技术人员|专技人员|教师|人员|定向)$")
_MIN_LEN = 4
_STOP = {"事业单位", "北京市部分事业单位", "所属事业单位"}


def _page_url(n):
    return BASE if n == 0 else urljoin(BASE, f"index_{n}.html")


def _extract_unit(title):
    name = _CUT.split(title, maxsplit=1)[0].strip()
    name = name.strip("　 ·-—")
    name = _TRAIL.sub("", name).strip()
    return name


def fetch(max_pages=8, sleep=1.0):
    seen = set()
    rows = []
    for n in range(max_pages):
        r = http_util.try_get(_page_url(n))
        if r is None or r.status_code != 200:
            continue
        sel = Selector(r.text)
        for a in sel.css("a"):
            title = (a.css("::text").get() or "").strip()
            href = a.attrib.get("href", "")
            if "招聘" not in title or len(title) < 8:
                continue
            name = _extract_unit(title)
            if len(name) < _MIN_LEN or name in seen or name in _STOP:
                continue
            seen.add(name)
            rows.append({
                "name": name,
                "official_url": None,
                "detail_url": urljoin(_page_url(n), href) if href else None,
                "unit_type": "事业单位",
                "source": SOURCE_NAME,
                "notice_title": title,
            })
        time.sleep(sleep)
    return rows


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    rows = fetch(max_pages=4)
    print(f"在招事业单位 {len(rows)} 家（抓取 4 页）")
    for r in rows[:25]:
        print("  ", r["name"])
