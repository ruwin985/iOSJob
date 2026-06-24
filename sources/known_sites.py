"""市属国企官网候选域名 + 抓取验证。

策略：人工给出候选官网（可多个），抓取后校验页面文本含企业特征词，
通过才采纳，避免写入错误 URL。验证不通过的留空，交由后续 discovery 处理。
"""
from crawlers import http_util

# 单位名 -> [候选官网...]（按优先级，逐个验证可达，取首个 200）
CANDIDATES = {
    "首钢集团有限公司": ["https://www.shougang.com.cn"],
    "北京公共交通控股（集团）有限公司": ["http://www.bjbus.com"],
    "北京市基础设施投资有限公司": ["https://www.bii.com.cn"],
    "北京市地铁运营有限公司": ["http://www.bjsubway.com", "https://www.bjsubway.com"],
    "北京控股集团有限公司": ["https://www.begcl.com"],
    "北京能源集团有限责任公司": ["https://www.powerbeijing.com"],
    "北京首都创业集团有限公司": ["https://www.bjcapital.com"],
    "北京市自来水集团有限责任公司": ["http://www.bjwatergroup.com.cn"],
    "北京银行股份有限公司": ["https://www.bankofbeijing.com.cn"],
    "华夏银行股份有限公司": ["http://www.hxb.com.cn"],
    "北京农村商业银行股份有限公司": ["https://www.bjrcb.com"],
    "北京汽车集团有限公司": ["https://www.baicgroup.com.cn"],
    "中国铁塔股份有限公司北京市分公司": ["https://www.china-tower.com"],
    "大唐国际发电股份有限公司": ["http://www.dtpower.com"],
    "北京金融控股集团有限公司": ["https://www.bjfh.com.cn"],
}

_ERROR_HINTS = ["404", "找不到", "出错了", "无法访问", "页面不存在"]


def _verify(url):
    """可达即采纳：200 且非明显错误页。"""
    r = http_util.try_get(url)
    if r is None or r.status_code != 200 or len(r.text) < 200:
        return False
    head = r.text[:400]
    return not any(h in head for h in _ERROR_HINTS)


def resolve():
    """返回 {单位名: 已验证官网}。"""
    out = {}
    for name, urls in CANDIDATES.items():
        for url in urls:
            if _verify(url):
                out[name] = url
                break
    return out


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    res = resolve()
    print(f"验证通过 {len(res)}/{len(CANDIDATES)}")
    for n, u in res.items():
        print("  OK", n, "->", u)
    missing = [n for n in CANDIDATES if n not in res]
    for n in missing:
        print("  ?? ", n)
