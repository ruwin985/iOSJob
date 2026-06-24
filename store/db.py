"""SQLite 存储层：units（单位）与 jobs（岗位）两张表，含去重写入。"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS units (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    unit_type     TEXT,                 -- 央企/市属国企/事业单位/子公司
    parent_id     INTEGER,
    official_url  TEXT,
    career_url    TEXT,
    ats_type      TEXT,                 -- beisen/dayee/moka/zhilian/generic
    region        TEXT,
    source        TEXT,
    created_at    TEXT,
    UNIQUE(name, unit_type)
);

CREATE TABLE IF NOT EXISTS jobs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_id       INTEGER REFERENCES units(id),
    job_title     TEXT,
    job_category  TEXT,
    location      TEXT,
    jd_text       TEXT,
    requirements  TEXT,
    salary        TEXT,
    publish_date  TEXT,
    apply_url     TEXT,
    is_ios        INTEGER DEFAULT 0,
    match_reason  TEXT,
    crawl_time    TEXT,
    dedup_key     TEXT UNIQUE
);
"""


@contextmanager
def connect():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)


def upsert_unit(conn, *, name, unit_type, parent_id=None, official_url=None,
                career_url=None, ats_type=None, region="北京", source=None):
    """按 (name, unit_type) 去重插入/更新，返回 unit id。"""
    now = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """INSERT INTO units(name, unit_type, parent_id, official_url, career_url,
                             ats_type, region, source, created_at)
           VALUES(?,?,?,?,?,?,?,?,?)
           ON CONFLICT(name, unit_type) DO UPDATE SET
               official_url=COALESCE(excluded.official_url, units.official_url),
               career_url =COALESCE(excluded.career_url,  units.career_url),
               ats_type   =COALESCE(excluded.ats_type,    units.ats_type),
               parent_id  =COALESCE(excluded.parent_id,   units.parent_id),
               source     =COALESCE(excluded.source,      units.source)
        """,
        (name, unit_type, parent_id, official_url, career_url,
         ats_type, region, source, now),
    )
    row = conn.execute(
        "SELECT id FROM units WHERE name=? AND unit_type=?", (name, unit_type)
    ).fetchone()
    return row["id"]


def insert_job(conn, *, unit_id, job_title, job_category=None, location=None,
               jd_text=None, requirements=None, salary=None, publish_date=None,
               apply_url=None, is_ios=False, match_reason=None):
    # 稳定去重键：同单位同岗位名视为同一条（apply_url 可能因深链格式变化）
    dedup_key = f"{unit_id}|{job_title}"
    now = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """INSERT OR IGNORE INTO jobs(unit_id, job_title, job_category, location,
               jd_text, requirements, salary, publish_date, apply_url,
               is_ios, match_reason, crawl_time, dedup_key)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (unit_id, job_title, job_category, location, jd_text, requirements,
         salary, publish_date, apply_url, int(is_ios), match_reason,
         now, dedup_key),
    )


def update_discovery(conn, unit_id, career_url=None, ats_type=None):
    conn.execute(
        """UPDATE units SET
               career_url=COALESCE(?, career_url),
               ats_type  =COALESCE(?, ats_type)
           WHERE id=?""",
        (career_url, ats_type, unit_id),
    )


def units_with_site(conn, unit_type=None, only_missing_career=False):
    """有官网、可做 discovery 的单位。"""
    sql = "SELECT * FROM units WHERE official_url IS NOT NULL"
    args = []
    if unit_type:
        sql += " AND unit_type=?"
        args.append(unit_type)
    if only_missing_career:
        sql += " AND career_url IS NULL"
    return conn.execute(sql, args).fetchall()


def all_units(conn, unit_type=None):
    if unit_type:
        return conn.execute(
            "SELECT * FROM units WHERE unit_type=?", (unit_type,)
        ).fetchall()
    return conn.execute("SELECT * FROM units").fetchall()
