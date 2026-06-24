"""抓取国务院国资委「央企名录」——含央企名称与官网链接。

数据源（移动版稳定可访问）：
  http://wap.sasac.gov.cn/n2588045/n27271785/n27271792/c14159097/content.html

返回 [{name, official_url, unit_type:'央企', source}] 列表。
注：央企总部多在北京，是否在京由后续岗位工作地点过滤再细化。
"""
import re

import httpx
from parsel import Selector

import config

SOURCE_URL = (
    "http://wap.sasac.gov.cn/n2588045/n27271785/n27271792/c14159097/content.html"
)
SOURCE_NAME = "国资委央企名录"


def _clean_name(text: str) -> str:
    text = text.strip()
    # 去掉括号内别名，如 中国旅游集团有限公司[香港中旅（集团）有限公司]
    text = re.split(r"[\[（(]", text, maxsplit=1)[0].strip()
    return text


def fetch():
    r = httpx.get(
        SOURCE_URL,
        timeout=config.REQUEST_TIMEOUT,
        headers={"User-Agent": config.USER_AGENT},
        follow_redirects=True,
    )
    r.raise_for_status()
    r.encoding = "utf-8"
    sel = Selector(r.text)

    seen = set()
    out = []
    for a in sel.css("a"):
        txt = (a.css("::text").get() or "").strip()
        href = (a.attrib.get("href") or "").strip()
        if not txt or not href.startswith("http"):
            continue
        if not ("公司" in txt or "集团" in txt):
            continue
        name = _clean_name(txt)
        if len(name) < 4 or name in seen:
            continue
        seen.add(name)
        out.append({
            "name": name,
            "official_url": href,
            "unit_type": "央企",
            "source": SOURCE_NAME,
        })
    return out


if __name__ == "__main__":
    rows = fetch()
    print(f"央企 {len(rows)} 家")
    for r in rows[:10]:
        print(r["name"], "->", r["official_url"])
