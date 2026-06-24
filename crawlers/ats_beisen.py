"""北森 ATS（zhiye.com 列表变体）岗位爬虫。

页面结构：{base}/szlist 社会招聘、/xzlist 校园招聘、/zblist 总部招聘，
服务端渲染 `ul.job-list > li`，分页 ?PageIndex=N。
字段：.s1 岗位名(含 J 编号)、.chaochu 文本含 招聘类别/招聘单位/工作城市/发布时间/薪资。

返回 [{job_title, job_category, location, salary, publish_date, apply_url, jd_text}]。
"""
import re
from urllib.parse import urljoin, urlparse

from parsel import Selector

LIST_PATHS = ["/szlist", "/xzlist", "/zblist"]
MAX_PAGES = 5  # 每个列表最多翻页数


def _base(career_url):
    u = urlparse(career_url)
    return f"{u.scheme}://{u.netloc}"


def _parse_field(texts, label):
    for t in texts:
        t = t.strip()
        if t.startswith(label):
            return t[len(label):].lstrip("：: ").strip()
    return None


def _parse_list_html(html, page_url):
    out = []
    sel = Selector(html)
    for li in sel.css(".job-list li"):
        title_raw = "".join(li.css(".s1 ::text").getall()).strip()
        title = re.sub(r"\s+", " ", title_raw).strip()
        if not title:
            continue
        fields = [t.strip() for t in li.css(".chaochu::text").getall() if t.strip()]
        href = li.css("a::attr(href)").get()
        out.append({
            "job_title": title,
            "job_category": _parse_field(fields, "招聘类别"),
            "unit_name": _parse_field(fields, "招聘单位"),
            "location": _parse_field(fields, "工作城市"),
            "publish_date": _parse_field(fields, "发布时间"),
            "salary": _parse_field(fields, "薪资区间") or _parse_field(fields, "薪资"),
            "apply_url": urljoin(page_url, href) if href else page_url,
            "jd_text": None,
        })
    return out


def crawl(career_url, render, max_pages=MAX_PAGES):
    """render: browser_util 的 render 函数。返回岗位 dict 列表。"""
    base = _base(career_url)
    jobs = []
    for path in LIST_PATHS:
        for page in range(1, max_pages + 1):
            url = f"{base}{path}" if page == 1 else f"{base}{path}/?PageIndex={page}"
            p = render(url, wait_ms=3500)
            if not p:
                break
            items = _parse_list_html(p["html"], p["url"])
            if not items:
                break  # 无更多岗位
            jobs.extend(items)
            if len(items) < 2:  # 末页通常很少
                break
    return jobs
