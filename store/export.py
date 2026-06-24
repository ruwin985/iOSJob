"""导出 units / jobs 到 Excel。"""
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

import config
from store.db import connect


def _dated(path):
    """在文件名后追加当前日期，如 ios_jobs_近半年.xlsx -> ios_jobs_近半年_2026-06-18.xlsx。"""
    p = Path(path)
    return p.with_name(f"{p.stem}_{date.today().isoformat()}{p.suffix}")

UNIT_COLS = ["id", "name", "unit_type", "parent_id", "official_url",
             "career_url", "ats_type", "region", "source"]
JOB_COLS = ["id", "unit_id", "job_title", "job_category", "location",
            "salary", "publish_date", "apply_url", "is_ios", "match_reason",
            "requirements", "publish_date", "crawl_time"]


def _dump_sheet(ws, rows, cols):
    ws.append(cols)
    for r in rows:
        ws.append([r[c] if c in r.keys() else None for c in cols])


def export_xlsx(path=None):
    path = path or _dated(config.EXPORT_XLSX)
    wb = Workbook()
    with connect() as conn:
        units = conn.execute("SELECT * FROM units").fetchall()
        jobs = conn.execute(
            "SELECT * FROM jobs ORDER BY is_ios DESC, id"
        ).fetchall()

    ws_jobs = wb.active
    ws_jobs.title = "jobs"
    _dump_sheet(ws_jobs, jobs, JOB_COLS)

    ws_units = wb.create_sheet("units")
    _dump_sheet(ws_units, units, UNIT_COLS)

    wb.save(path)
    return path, len(units), len(jobs)


# iOS 专表列（招聘网页地址置于显眼位置）
IOS_COLS = [
    ("单位名称", "unit_name"), ("岗位名称", "job_title"),
    ("工作地点", "location"), ("招聘网页地址", "apply_url"),
    ("发布日期", "publish_date"), ("薪资", "salary"),
    ("岗位类别", "job_category"), ("命中原因", "match_reason"),
    ("单位类型", "unit_type"), ("抓取时间", "crawl_time"),
]


def export_ios_recent(path=None, months=None):
    """导出近 N 个月内、命中关键词、且工作地点在北京的 iOS 岗位（含招聘网页地址）。

    过滤条件：
      - is_ios = 1（命中 iOS 关键词）
      - 工作地点含“北京”
      - publish_date 在 cutoff 之后，或日期缺失（不丢弃可能相关的岗位）
    """
    path = path or _dated(config.IOS_EXPORT_XLSX)
    months = months or config.RECENT_MONTHS
    cutoff = (date.today() - timedelta(days=months * 31)).isoformat()

    with connect() as conn:
        rows = conn.execute(
            """SELECT j.*, u.name AS unit_name, u.unit_type AS unit_type
               FROM jobs j JOIN units u ON j.unit_id = u.id
               WHERE j.is_ios = 1
                 AND j.location LIKE '%北京%'
                 AND (j.publish_date IS NULL OR j.publish_date >= ?)
               ORDER BY j.publish_date DESC""",
            (cutoff,),
        ).fetchall()

    wb = Workbook()
    ws = wb.active
    ws.title = "iOS岗位_近半年"
    ws.append([h for h, _ in IOS_COLS])
    for r in rows:
        ws.append([r[k] if k in r.keys() else None for _, k in IOS_COLS])
    wb.save(path)
    return path, len(rows), cutoff


if __name__ == "__main__":
    p, nu, nj = export_xlsx()
    print(f"exported -> {p}  units={nu} jobs={nj}")
    pi, ni, cut = export_ios_recent()
    print(f"iOS近半年 -> {pi}  rows={ni}  cutoff>={cut}")
