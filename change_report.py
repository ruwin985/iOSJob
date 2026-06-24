#!/usr/bin/env python3
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path('/Users/zyb/Documents/北京招聘HC').resolve()
STATE_DIR = ROOT / '.automation_state'
SNAPSHOT_FILE = STATE_DIR / 'snapshot.json'
REPORT_FILE = STATE_DIR / 'latest_report.md'
MAIL_STATUS_FILE = STATE_DIR / 'last_mail_status.txt'
IGNORE_DIRS = {
    '.git',
    '.venv',
    '__pycache__',
    '.automation_state',
    '.claude',
}
IGNORE_FILES = {
    '.DS_Store',
}
IGNORE_GLOBS = {
    'data/.~*',
    'data/*.xlsx',
    'data/*.db',
    'data/*.log',
}
MAX_HASH_BYTES = 1024 * 1024
MAIL_TO = 'haoruiwen@zuoyebang.com'
MAIL_SUBJECT_PREFIX = '[工程变化清单] 北京招聘HC'


def file_digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open('rb') as handle:
        hasher.update(handle.read(MAX_HASH_BYTES))
    stat = path.stat()
    hasher.update(str(stat.st_size).encode())
    hasher.update(str(int(stat.st_mtime)).encode())
    return hasher.hexdigest()


def should_skip(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    rel_str = rel.as_posix()
    parts = set(rel.parts)
    if parts & IGNORE_DIRS:
        return True
    if path.name in IGNORE_FILES:
        return True
    return any(fnmatch.fnmatch(rel_str, pattern) for pattern in IGNORE_GLOBS)


def build_snapshot() -> dict[str, dict[str, int | str]]:
    snapshot: dict[str, dict[str, int | str]] = {}
    for path in ROOT.rglob('*'):
        if not path.is_file() or should_skip(path):
            continue
        rel = path.relative_to(ROOT).as_posix()
        stat = path.stat()
        snapshot[rel] = {
            'size': stat.st_size,
            'mtime': int(stat.st_mtime),
            'digest': file_digest(path),
        }
    return snapshot


def load_snapshot() -> dict[str, dict[str, int | str]]:
    if not SNAPSHOT_FILE.exists():
        return {}
    return json.loads(SNAPSHOT_FILE.read_text(encoding='utf-8'))


def format_time(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')


def render_report(prev: dict, curr: dict) -> str:
    prev_keys = set(prev)
    curr_keys = set(curr)
    added = sorted(curr_keys - prev_keys)
    removed = sorted(prev_keys - curr_keys)
    modified = sorted(
        path for path in (curr_keys & prev_keys)
        if curr[path]['digest'] != prev[path]['digest']
    )

    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    lines = [
        f'# 工程变化清单 ({now})',
        '',
        f'- 监控目录: `{ROOT}`',
        f'- 新增: {len(added)}',
        f'- 修改: {len(modified)}',
        f'- 删除: {len(removed)}',
        '',
    ]

    def add_section(title: str, items: list[str], source: dict) -> None:
        lines.append(f'## {title}')
        if not items:
            lines.append('- 无')
            lines.append('')
            return
        for rel in items:
            meta = source.get(rel)
            if meta:
                lines.append(f"- `{rel}` (mtime: {format_time(int(meta['mtime']))}, size: {meta['size']} bytes)")
            else:
                lines.append(f'- `{rel}`')
        lines.append('')

    add_section('新增文件', added, curr)
    add_section('修改文件', modified, curr)
    add_section('删除文件', removed, prev)
    return '\n'.join(lines)


def send_mail(report: str) -> None:
    subject = f"{MAIL_SUBJECT_PREFIX} {datetime.now().strftime('%Y-%m-%d')}"
    applescript = '''
set recipientAddress to system attribute "CHANGE_REPORT_MAIL_TO"
set subjectLine to system attribute "CHANGE_REPORT_MAIL_SUBJECT"
set reportBody to system attribute "CHANGE_REPORT_MAIL_BODY"

tell application "Mail"
    activate
    set newMessage to make new outgoing message with properties {subject:subjectLine, content:reportBody & return & return, visible:false}
    tell newMessage
        make new to recipient at end of to recipients with properties {address:recipientAddress}
        send
    end tell
end tell
'''
    env = os.environ.copy()
    env['CHANGE_REPORT_MAIL_TO'] = MAIL_TO
    env['CHANGE_REPORT_MAIL_SUBJECT'] = subject
    env['CHANGE_REPORT_MAIL_BODY'] = report
    subprocess.run(['/usr/bin/osascript', '-e', applescript], check=True, env=env)
    MAIL_STATUS_FILE.write_text(f'sent {datetime.now().isoformat()} to {MAIL_TO}\n', encoding='utf-8')


def main() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    previous = load_snapshot()
    current = build_snapshot()
    report = render_report(previous, current)
    REPORT_FILE.write_text(report, encoding='utf-8')
    SNAPSHOT_FILE.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding='utf-8')
    send_mail(report)
    print(report)


if __name__ == '__main__':
    main()
