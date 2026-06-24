"""主编排入口。

用法：
  python pipeline.py --stage list      # 构建单位名单 → DB + companies.json
  python pipeline.py --export          # 导出 Excel
"""
import argparse
import json
import time
import warnings

import config
from sources import (
    sasac_central, sasac_beijing, sydw_beijing, sydw_rsj, high_value, known_sites,
)
from store import db, export

warnings.filterwarnings("ignore")


def stage_list():
    """汇总三大来源 → 写入 units 表 + 导出 companies.json。"""
    db.init_db()
    all_rows = []
    for mod in (sasac_central, sasac_beijing, sydw_beijing, sydw_rsj, high_value):
        try:
            rows = mod.fetch()
            print(f"[{mod.__name__}] {len(rows)} 家")
            all_rows.extend(rows)
        except Exception as ex:  # 单一来源失败不阻断其它来源
            print(f"[{mod.__name__}] 失败: {type(ex).__name__}: {ex}")

    # 市属国企官网（候选域名 + 抓取验证）
    print("验证市属国企官网...")
    verified = known_sites.resolve()
    print(f"市属国企官网已验证 {len(verified)} 家")

    with db.connect() as conn:
        for r in all_rows:
            db.upsert_unit(
                conn,
                name=r["name"],
                unit_type=r["unit_type"],
                official_url=r.get("official_url") or verified.get(r["name"]),
                career_url=r.get("career_url"),
                ats_type=r.get("ats_type"),
                source=r.get("source"),
            )
        units = [dict(u) for u in db.all_units(conn)]

    config.COMPANIES_JSON.write_text(
        json.dumps(units, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    by_type = {}
    for u in units:
        by_type[u["unit_type"]] = by_type.get(u["unit_type"], 0) + 1
    print(f"\n单位总数 {len(units)}  ->  {config.COMPANIES_JSON}")
    for t, n in by_type.items():
        print(f"  {t}: {n}")


def stage_discover(limit=None, unit_type=None):
    """渲染各单位官网，定位招聘页 + 识别 ATS，回填 units 表。"""
    from crawlers.browser_util import browser
    from discovery import find_career_page

    db.init_db()
    with db.connect() as conn:
        units = db.units_with_site(conn, unit_type=unit_type,
                                   only_missing_career=True)
    if limit:
        units = units[:limit]
    print(f"待 discover 单位 {len(units)} 家")

    found_career = found_ats = 0
    with browser() as render:
        with db.connect() as conn:
            for i, u in enumerate(units, 1):
                try:
                    cu, ats = find_career_page.find(u["official_url"], render)
                except Exception as ex:
                    cu, ats = None, None
                    print(f"  [{i}] {u['name']} ERR {type(ex).__name__}")
                if cu or ats:
                    db.update_discovery(conn, u["id"], career_url=cu, ats_type=ats)
                found_career += bool(cu)
                found_ats += bool(ats)
                print(f"  [{i}/{len(units)}] {u['name']}  ats={ats}  career={cu}")
    print(f"\n完成：招聘页 {found_career} 家，识别 ATS {found_ats} 家")


def stage_crawl(limit=None, unit_type=None, ios_only=False):
    """按 ATS 类型分派爬虫抓岗位 → iOS 过滤 → 写 jobs 表。"""
    from crawlers.browser_util import browser
    from crawlers import ats_beisen, ats_beisen_api, ats_wecruit, site_generic
    from extract import filter_ios

    db.init_db()
    with db.connect() as conn:
        units = conn.execute(
            "SELECT * FROM units WHERE career_url IS NOT NULL"
            + (" AND unit_type=?" if unit_type else ""),
            ([unit_type] if unit_type else []),
        ).fetchall()
    if limit:
        units = units[:limit]
    print(f"待抓取单位 {len(units)} 家")

    total_jobs = ios_jobs = 0
    with browser() as render:
        with db.connect() as conn:
            for i, u in enumerate(units, 1):
                ats = u["ats_type"]
                try:
                    if ats == "wecruit":
                        jobs = ats_wecruit.crawl(u["career_url"])
                    elif ats == "beisen":
                        # 先试新版北森 JSON 接口，失败回退旧版 /szlist 渲染
                        if ats_beisen_api.probe(u["career_url"]):
                            jobs = ats_beisen_api.crawl(u["career_url"])
                        else:
                            jobs = ats_beisen.crawl(u["career_url"], render)
                    else:
                        jobs = site_generic.crawl(u["career_url"], render)
                except Exception as ex:
                    print(f"  [{i}] {u['name']} ERR {type(ex).__name__}: {ex}")
                    continue

                n_ios = 0
                for j in jobs:
                    is_ios, reason = filter_ios.match_ios(j["job_title"], j.get("jd_text") or "")
                    if ios_only and not is_ios:
                        continue
                    db.insert_job(
                        conn, unit_id=u["id"],
                        job_title=j["job_title"], job_category=j.get("job_category"),
                        location=j.get("location"), jd_text=j.get("jd_text"),
                        salary=j.get("salary"), publish_date=j.get("publish_date"),
                        # 保证每条都有网页地址：岗位深链 > 招聘页 > 官网
                        apply_url=(j.get("apply_url") or u["career_url"]
                                   or u["official_url"]),
                        is_ios=is_ios, match_reason=reason,
                    )
                    n_ios += bool(is_ios)
                total_jobs += len(jobs)
                ios_jobs += n_ios
                tag = f"  ★iOS={n_ios}" if n_ios else ""
                print(f"  [{i}/{len(units)}] {u['name'][:22]:24} ats={ats or '-':7} 岗位={len(jobs)}{tag}")
                time.sleep(config.RATE_LIMIT_SECONDS)  # 限速，降低被封概率
    print(f"\n完成：共抓 {total_jobs} 岗位，iOS 命中 {ios_jobs}")


def stage_export():
    path, nu, nj = export.export_xlsx()
    print(f"导出 -> {path}  units={nu} jobs={nj}")
    pi, ni, cut = export.export_ios_recent()
    print(f"iOS近半年 -> {pi}  共 {ni} 条  (发布日期 >= {cut})")


def stage_export_ios_recent():
    pi, ni, cut = export.export_ios_recent()
    print(f"iOS近半年 -> {pi}  共 {ni} 条  (发布日期 >= {cut})")


def run_daily():
    """每日任务：刷新名单 → 发现新单位招聘页 → 抓岗位 → 导出 iOS 近半年专表。"""
    from datetime import datetime
    print(f"===== 每日任务开始 {datetime.now():%Y-%m-%d %H:%M} =====")
    stage_list()
    stage_discover()          # 仅补发现 career_url 为空的单位
    stage_crawl()
    stage_export()
    print(f"===== 每日任务结束 {datetime.now():%Y-%m-%d %H:%M} =====")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["list", "discover", "crawl"], help="执行阶段")
    ap.add_argument("--export", action="store_true", help="导出 Excel")
    ap.add_argument("--limit", type=int, help="限制单位数（调试用）")
    ap.add_argument("--type", dest="unit_type",
                    help="只处理某类单位：央企/市属国企/事业单位")
    ap.add_argument("--ios-only", action="store_true", help="crawl 时仅保存 iOS 岗位")
    ap.add_argument("--daily", action="store_true", help="每日全流程：名单→发现→抓取→导出")
    args = ap.parse_args()

    if args.daily:
        run_daily()
        return
    if args.stage == "list":
        stage_list()
    if args.stage == "discover":
        stage_discover(limit=args.limit, unit_type=args.unit_type)
    if args.stage == "crawl":
        stage_crawl(limit=args.limit, unit_type=args.unit_type, ios_only=args.ios_only)
    if args.export:
        stage_export()
        return
    if not args.stage and not args.export:
        stage_export_ios_recent()
        return


if __name__ == "__main__":
    main()
