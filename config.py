"""全局配置：关键词、地区、ATS 域名表、限速等。"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "jobs.db"
COMPANIES_JSON = DATA_DIR / "companies.json"
EXPORT_XLSX = DATA_DIR / "jobs.xlsx"
IOS_EXPORT_XLSX = DATA_DIR / "ios_jobs_近半年.xlsx"
RECENT_MONTHS = 6  # 仅导出近 N 个月内发布的岗位
CACHE_DIR = DATA_DIR / "cache"
CACHE_DIR.mkdir(exist_ok=True)

# 抓取限速与请求
REQUEST_TIMEOUT = 20
RATE_LIMIT_SECONDS = 1.0  # 每请求最小间隔
MAX_RETRIES = 3
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# iOS 岗位识别关键词（命中标题或 JD 即标记）
IOS_KEYWORDS = [
    "ios", "objective-c", "objective c", "swift", "swiftui",
    "移动端开发", "客户端开发", "移动开发", "app开发", "苹果开发","客户端"
]
# 排除误命中（如 "Android/iOS" 里只想要 iOS 的可保留；这里仅做噪声过滤）
IOS_NEGATIVE = ["仅android", "android only"]

# 目标地区关键词（工作地点过滤）
REGION_KEYWORDS = ["北京", "beijing"]

# ATS 平台域名特征 → 平台类型
ATS_DOMAINS = {
    "beisen": ["zhiye.com", "nbosshr.com", "italent.cn", "beisen.com"],
    "wecruit": ["hotjob.cn"],  # 北森 Wecruit（明文 form 接口）
    "dayee": ["dayee.com", "dayeasy.com.cn"],
    "moka": ["mokahr.com"],
    "zhilian": ["zhaopin.com", "highpin.cn"],
}

# 招聘页常见路径（官网探测用）
CAREER_PATHS = [
    "/careers", "/career", "/zhaopin", "/join", "/jobs",
    "/recruit", "/recruitment", "/hr", "/rczp", "/zp",
]
