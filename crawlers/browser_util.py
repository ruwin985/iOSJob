"""Playwright 浏览器工具：渲染 JS 页面、提取链接。单浏览器复用。

国企/政府官网大量是 SPA / JS 菜单，静态 HTML 抓不到招聘入口，需渲染。
"""
from contextlib import contextmanager

from playwright.sync_api import sync_playwright

import config

_LINK_JS = (
    "els => els.map(e => ({t: (e.innerText||'').trim().slice(0,30), h: e.href}))"
    ".filter(x => x.h && x.h.startsWith('http'))"
)


@contextmanager
def browser():
    """yield 一个 render(url) 函数。"""
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=config.USER_AGENT, ignore_https_errors=True)

        def render(url, wait_ms=2000, timeout=20000):
            """渲染 url，返回 {'url','html','links':[(text,href)],'frames':[urls]}。失败返回 None。"""
            page = ctx.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=timeout)
                page.wait_for_timeout(wait_ms)
                links = page.eval_on_selector_all("a", _LINK_JS)
                frames = [f.url for f in page.frames if f.url.startswith("http")]
                html = page.content()
                final_url = page.url
                return {
                    "url": final_url,
                    "html": html,
                    "links": [(l["t"], l["h"]) for l in links],
                    "frames": frames,
                }
            except Exception:
                return None
            finally:
                page.close()

        try:
            yield render
        finally:
            ctx.close()
            b.close()
