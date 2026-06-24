"""通用站点爬虫（非 ATS 官网招聘页的兜底）。

官网招聘页结构各异，无法统一精确解析。策略：
  1. 渲染招聘页，必要时下钻一层（社会招聘/职位列表等子链接）。
  2. 收集“像职位标题”的链接（含 工程师/开发/岗/师 或 iOS 关键词）作为候选岗位。
  3. 候选岗位交由 filter_ios 标记 is_ios。

字段以 job_title + apply_url + 来源页为主，JD/薪资等通用站点常缺失（schema 允许空）。
"""
import re
from urllib.parse import urljoin, urlparse

# 进入职位列表的子链接关键词（下钻一层）
DRILL_KW = ("社会招聘", "校园招聘", "招聘信息", "职位", "岗位", "职位列表",
            "招贤纳士", "诚聘", "招聘公告")
# “像职位标题”的关键词
JOB_TITLE_KW = ("工程师", "开发", "岗", "经理", "主管", "专员", "设计师",
                "架构师", "研究员", "ios", "android", "客户端", "移动端", "app")
# 噪声（导航/栏目，非具体职位）
NOISE = ("招聘流程", "招聘公告", "人才理念", "人才战略", "联系我们", "更多",
         "首页", "下一页", "上一页", "招聘信息", "社会招聘", "校园招聘")

_TITLE_LEN = (3, 40)


def _looks_like_job(text):
    t = text.strip()
    if not (_TITLE_LEN[0] <= len(t) <= _TITLE_LEN[1]):
        return False
    if t in NOISE:
        return False
    tl = t.lower()
    return any(k in tl for k in JOB_TITLE_KW)


def _collect_jobs(page, source_url):
    jobs = []
    seen = set()
    for text, href in page["links"]:
        t = text.strip()
        if not _looks_like_job(t) or t in seen:
            continue
        seen.add(t)
        jobs.append({
            "job_title": t,
            "job_category": None,
            "unit_name": None,
            "location": None,
            "publish_date": None,
            "salary": None,
            "apply_url": href or source_url,
            "jd_text": None,
        })
    return jobs


def crawl(career_url, render, drill=True):
    """返回候选岗位 dict 列表。"""
    page = render(career_url, wait_ms=3000)
    if not page:
        return []
    jobs = _collect_jobs(page, page["url"])

    if drill and len(jobs) < 3:
        # 招聘页可能只是入口，下钻一层到职位列表
        home_root = ".".join((urlparse(career_url).hostname or "").split(".")[-2:])
        drilled = 0
        for text, href in page["links"]:
            if drilled >= 3:
                break
            if not any(k in text for k in DRILL_KW):
                continue
            host = (urlparse(href).hostname or "")
            if ".".join(host.split(".")[-2:]) != home_root:
                continue
            sub = render(href, wait_ms=3000)
            if sub:
                jobs.extend(_collect_jobs(sub, sub["url"]))
                drilled += 1

    # 去重（按标题+链接）
    uniq, keys = [], set()
    for j in jobs:
        k = (j["job_title"], j["apply_url"])
        if k not in keys:
            keys.add(k)
            uniq.append(j)
    return uniq
