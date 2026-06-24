"""抓取北京市国资委「国企之窗」——市属监管企业 + 双管企业名单。

数据源：
  监管企业 https://gzw.beijing.gov.cn/yggq/jgqy/
  双管企业 https://gzw.beijing.gov.cn/yggq/sgqy/

返回 [{name, official_url(详情页), unit_type:'市属国企', source}] 列表。
官网链接由后续 discovery 阶段定位；此处 official_url 暂存详情页 URL 备查。
"""
from urllib.parse import urljoin

import httpx
from parsel import Selector

import config

PAGES = [
    ("https://gzw.beijing.gov.cn/yggq/jgqy/", "北京国资委-监管企业"),
    ("https://gzw.beijing.gov.cn/yggq/sgqy/", "北京国资委-双管企业"),
]


def _fetch_page(url, source_name):
    r = httpx.get(
        url,
        timeout=config.REQUEST_TIMEOUT,
        headers={"User-Agent": config.USER_AGENT},
        follow_redirects=True,
        verify=False,
    )
    r.raise_for_status()
    r.encoding = "utf-8"
    sel = Selector(r.text)
    out = []
    for a in sel.css("a"):
        txt = (a.css("::text").get() or "").strip()
        href = (a.attrib.get("href") or "").strip()
        if len(txt) < 4 or not ("公司" in txt or "集团" in txt or "总公司" in txt):
            continue
        detail = urljoin(url, href) if href else None
        out.append({
            "name": txt,
            "official_url": None,
            "detail_url": detail,
            "unit_type": "市属国企",
            "source": source_name,
        })
    return out


def fetch():
    seen = set()
    rows = []
    for url, src in PAGES:
        for item in _fetch_page(url, src):
            if item["name"] in seen:
                continue
            seen.add(item["name"])
            rows.append(item)
    return rows


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    rows = fetch()
    print(f"市属国企/双管企业 {len(rows)} 家")
    for r in rows[:12]:
        print(" ", r["name"], "|", r["source"])
