"""识别招聘页所用的 ATS 招聘系统平台。

依据 URL 域名 / 页面中出现的 ATS 域名判断。大量央企国企招聘托管在少数 ATS 上，
识别后可用统一爬虫覆盖大批单位。
"""
import re
from urllib.parse import urlparse

import config


def _host_matches(host, domain):
    """host 恰为 domain 或其子域（避免 zhaopin.comac.cc 误命中 zhaopin.com）。"""
    return host == domain or host.endswith("." + domain)


def by_url(url):
    """按 URL 域名判断 ATS 类型，命中返回类型名，否则 None。"""
    if not url:
        return None
    host = (urlparse(url).hostname or "").lower()
    for ats, domains in config.ATS_DOMAINS.items():
        if any(_host_matches(host, d) for d in domains):
            return ats
    return None


def by_blob(text_or_links):
    """在 html/链接文本中查找 ATS 域名（要求域名前为 / . 或边界，避免子串误判）。"""
    if not text_or_links:
        return None
    blob = text_or_links.lower()
    for ats, domains in config.ATS_DOMAINS.items():
        for d in domains:
            if re.search(r"(?://|\.)" + re.escape(d) + r"(?:[/:?]|$)", blob):
                return ats
    return None


def detect(career_url=None, html=None, links=None, frames=None):
    """综合判断：career_url 域名 > frame/iframe 域名 > 页面链接/html。"""
    ats = by_url(career_url)
    if ats:
        return ats
    for fu in frames or []:
        ats = by_url(fu)
        if ats:
            return ats
    blob = ""
    if links:
        blob += " ".join(h for _, h in links)
    if html:
        blob += " " + html
    return by_blob(blob)
