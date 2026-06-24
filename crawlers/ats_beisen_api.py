"""新版北森 ATS（italent SPA）岗位爬虫——直接调用 JSON 接口。

接口：POST {base}/api/Jobad/GetJobAdPageList
body：{"PageIndex":N,"PageSize":50,"Category":["1"|"2"],"KeyWords":"",...}
  Category "1"=社会招聘, "2"=校园招聘
返回 Data[]：JobAdName / LocNames / Duty / Require / ClassificationOne(单位) / PostDate / Salary。
"""
from urllib.parse import urlparse

from crawlers import http_util

API_PATH = "/api/Jobad/GetJobAdPageList"
CATEGORIES = ["1", "2"]  # 社会 + 校园
PAGE_SIZE = 50
MAX_PAGES = 20
DISPLAY_FIELDS = ["Category", "Kind", "LocId", "PostDate",
                  "ClassificationOne", "Salary", "Duty", "Require"]


def _base(career_url):
    u = urlparse(career_url)
    return f"{u.scheme}://{u.netloc}"


def _norm(item, base):
    locs = item.get("LocNames") or []
    jid = item.get("JobAdId")
    return {
        "job_title": item.get("JobAdName"),
        "job_category": item.get("Category"),
        "unit_name": item.get("ClassificationOne"),
        "location": ", ".join(locs) if locs else None,
        "publish_date": (item.get("PostDate") or "")[:10] or None,
        "salary": item.get("Salary"),
        "apply_url": f"{base}/jobs/{jid}" if jid else None,  # 北森职位详情深链
        "jd_text": " ".join(x for x in [item.get("Duty"), item.get("Require")] if x) or None,
    }


def crawl(career_url, render=None, keywords=""):
    """render 参数仅为与其它爬虫签名一致，本爬虫不使用浏览器。"""
    base = _base(career_url)
    api = base + API_PATH
    jobs = []
    for cat in CATEGORIES:
        for page in range(MAX_PAGES):
            payload = {
                "PageIndex": page, "PageSize": PAGE_SIZE,
                "Category": [cat], "KeyWords": keywords,
                "SpecialType": 0, "PortalId": "",
                "DisplayFields": DISPLAY_FIELDS,
            }
            data = http_util.post_json(api, payload)
            if not data or data.get("Code") != 200:
                break
            items = data.get("Data") or []
            if not items:
                break
            jobs.extend(_norm(it, base) for it in items)
            total = data.get("Count") or data.get("Total") or 0
            if (page + 1) * PAGE_SIZE >= total:
                break
    return jobs


def probe(career_url):
    """判断是否为新版北森（API 可用）。"""
    data = http_util.post_json(_base(career_url) + API_PATH, {
        "PageIndex": 0, "PageSize": 1, "Category": ["1"],
        "KeyWords": "", "SpecialType": 0, "PortalId": "",
        "DisplayFields": DISPLAY_FIELDS,
    })
    return bool(data and data.get("Code") == 200)


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    from extract import filter_ios
    for site in ["https://baicgroup.zhiye.com/", "https://cmhk.zhiye.com/"]:
        js = crawl(site)
        ios = [j for j in js if filter_ios.match_ios(j["job_title"], j.get("jd_text") or "")[0]]
        print(f"{site}  岗位={len(js)}  iOS={len(ios)}")
        for j in ios[:6]:
            print("   IOS:", j["job_title"], "|", j["location"], "|", j["unit_name"])
