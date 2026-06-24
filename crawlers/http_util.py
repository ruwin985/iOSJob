"""健壮的共享 HTTP 客户端。

国企/政府网站常见：老旧 TLS（需 legacy renegotiation、低 SECLEVEL）、
自签证书、反爬。这里统一一个放宽 TLS 的 httpx Client 供所有抓取模块复用。
"""
import ssl

import httpx

import config

OP_LEGACY_SERVER_CONNECT = 0x4  # 允许不安全的 legacy 重协商（部分老网站需要）


def _build_ssl_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ctx.options |= OP_LEGACY_SERVER_CONNECT
    try:
        ctx.set_ciphers("DEFAULT@SECLEVEL=1")
    except ssl.SSLError:
        pass
    return ctx


_SSL_CTX = _build_ssl_context()

DEFAULT_HEADERS = {
    "User-Agent": config.USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def get(url, *, timeout=None, headers=None, **kw):
    """单次 GET，返回 httpx.Response（已设 encoding）。异常向上抛。"""
    timeout = timeout or config.REQUEST_TIMEOUT
    h = dict(DEFAULT_HEADERS)
    if headers:
        h.update(headers)
    with httpx.Client(verify=_SSL_CTX, timeout=timeout,
                      follow_redirects=True, headers=h) as c:
        r = c.get(url, **kw)
    r.encoding = r.charset_encoding or "utf-8"
    return r


def try_get(url, **kw):
    """容错 GET：失败返回 None，不抛异常。"""
    try:
        return get(url, **kw)
    except Exception:
        return None


def post_form(url, data, *, params=None, timeout=None, headers=None, referer=None):
    """POST x-www-form-urlencoded，返回解析后的 dict；失败返回 None。"""
    timeout = timeout or config.REQUEST_TIMEOUT
    h = dict(DEFAULT_HEADERS)
    h["Content-Type"] = "application/x-www-form-urlencoded"
    h["Accept"] = "application/json"
    if referer:
        h["Referer"] = referer
    if headers:
        h.update(headers)
    try:
        with httpx.Client(verify=_SSL_CTX, timeout=timeout,
                          follow_redirects=True, headers=h) as c:
            r = c.post(url, data=data, params=params)
        if r.status_code != 200:
            return None
        return r.json()
    except Exception:
        return None


def post_json(url, payload, *, timeout=None, headers=None):
    """POST JSON，返回解析后的 dict；失败返回 None。"""
    timeout = timeout or config.REQUEST_TIMEOUT
    h = dict(DEFAULT_HEADERS)
    h["Content-Type"] = "application/json"
    if headers:
        h.update(headers)
    try:
        with httpx.Client(verify=_SSL_CTX, timeout=timeout,
                          follow_redirects=True, headers=h) as c:
            r = c.post(url, json=payload)
        if r.status_code != 200:
            return None
        return r.json()
    except Exception:
        return None
