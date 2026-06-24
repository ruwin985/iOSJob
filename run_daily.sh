#!/bin/bash
# 每日招聘抓取任务：刷新名单 → 发现招聘页 → 抓岗位 → 导出 iOS 近半年专表
# 由 crontab 每天 10:20 调用。日志写入 data/daily.log
cd "$(dirname "$0")" || exit 1
mkdir -p data
echo "==== $(date '+%Y-%m-%d %H:%M:%S') 任务启动 ====" >> data/daily.log
./.venv/bin/python -u pipeline.py --daily >> data/daily.log 2>&1
echo "==== $(date '+%Y-%m-%d %H:%M:%S') 任务结束 ====" >> data/daily.log
