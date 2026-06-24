"""北森 Wecruit（hotjob.cn）岗位爬虫——明文 form 接口。

接口：POST {host}/wecruit/positionInfo/listPosition/{suiteKey}
body：isFrompb=true&recruitType={1校招|2社招}&pageSize=50&currentPage=N
响应：data.pageForm.{totalPage, pageData[]}
字段：postName / postTypeName / workPlaceStr / company / department / publishDate / postId。

适用：中移动信息技术(中国移动)、招商局子品牌等使用 wecruit.hotjob.cn 的雇主。
career_url 形如 https://wecruit.hotjob.cn/SUxxxx/pb/social.html
"""
import re
import time
from urllib.parse import urlparse

from crawlers import http_util

RECRUIT_TYPES = [2, 1]  # 社招 + 校招
PAGE_SIZE = 50
MAX_PAGES = 30

_SUITE_RE = re.compile(r"/(SU[0-9a-fA-F]+)")


def parse_suite(url):
    """从 wecruit URL 提取 suiteKey（SU... 段）。"""
    m = _SUITE_RE.search(url or "")
    return m.group(1) if m else None


def _host(url):
    u = urlparse(url)
    return f"{u.scheme}://{u.netloc}"


def _norm(item, detail_base):
    pid = item.get("postId")
    return {
        "job_title": item.get("postName"),
        "job_category": item.get("postTypeName"),
        "unit_name": item.get("company") or item.get("department"),
        "location": item.get("workPlaceStr"),
        "publish_date": (item.get("publishDate") or "")[:10] or None,
        "salary": item.get("salaryStr") or None,
        # Wecruit 为 hash 路由 SPA，职位深链形如 .../pb/social.html#/jobDetail/{postId}
        "apply_url": f"{detail_base}#/jobDetail/{pid}" if pid else detail_base,
        "jd_text": None,
    }


def crawl(career_url, render=None):
    suite = parse_suite(career_url)
    if not suite:
        return []
    host = _host(career_url)
    ref = f"{host}/{suite}/pb/social.html"
    api = f"{host}/wecruit/positionInfo/listPosition/{suite}"

    jobs = []
    for rt in RECRUIT_TYPES:
        for page in range(1, MAX_PAGES + 1):
            data = http_util.post_form(
                api,
                {"isFrompb": "true", "recruitType": rt,
                 "pageSize": PAGE_SIZE, "currentPage": page},
                params={"iSaJAx": "isAjax", "request_locale": "zh_CN",
                        "t": int(time.time() * 1000)},
                referer=ref,
            )
            pf = (data or {}).get("data", {}).get("pageForm") if data else None
            if not pf:
                break
            items = pf.get("pageData") or []
            if not items:
                break
            jobs.extend(_norm(it, ref) for it in items)
            if page >= (pf.get("totalPage") or 1):
                break
    return jobs


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    from extract import filter_ios
    url = "https://wecruit.hotjob.cn/SU60fa4d4e2f9d247b98de3fdc/pb/social.html"
    js = crawl(url)
    ios = [j for j in js if filter_ios.match_ios(j["job_title"])[0]]
    print(f"Wecruit 岗位={len(js)}  iOS(标题)={len(ios)}")
    for j in js[:5]:
        print("  ", j["job_title"], "|", j["location"], "|", j["unit_name"])
    for j in ios:
        print("  IOS:", j["job_title"], "|", j["location"])
