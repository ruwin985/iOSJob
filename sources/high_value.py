"""高价值 iOS 雇主直配名单。

部分高频招 iOS 的国企（电信/互联网类）招聘藏在子公司专用招聘站，
主门户难自动发现。此处直接登记其招聘站 URL + ATS 类型，跳过 discovery，
crawl 阶段按 ats_type 分派抓取。

career_url 与 ats_type 已知，故 official_url 也填招聘站，便于统一处理。
"""
import config  # noqa: F401

SOURCE_NAME = "高价值雇主直配"

# (单位名, 母体, ATS类型, 招聘站URL)
ENTRIES = [
    ("中移动信息技术有限公司", "中国移动", "wecruit",
     "https://wecruit.hotjob.cn/SU60fa4d4e2f9d247b98de3fdc/pb/social.html"),
    ("中移互联网有限公司", "中国移动", "wecruit",
     "https://wecruit.hotjob.cn/SU63883ddf0dcad415783e00a9/pb/social.html"),
]


def fetch():
    return [
        {
            "name": name,
            "official_url": url,
            "career_url": url,
            "ats_type": ats,
            "unit_type": "央企",      # 均为央企（中国移动）子公司
            "parent": parent,
            "source": SOURCE_NAME,
        }
        for name, parent, ats, url in ENTRIES
    ]


if __name__ == "__main__":
    for r in fetch():
        print(r["name"], "|", r["ats_type"], "|", r["career_url"])
