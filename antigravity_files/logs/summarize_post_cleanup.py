import os
import json
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
with open(os.path.join(ROOT, 'antigravity_files', 'logs', 'cleanup_move_log.json'), 'r', encoding='utf-8') as f:
    mlog = json.load(f)

cat_counts = {}
for m in mlog['moved']:
    c = m['category']
    cat_counts[c] = cat_counts.get(c, 0) + 1

# Scan remaining active project (excluding .git, isolated_files, __pycache__, .pytest_cache)
active_top = {}
active_root_files = []
for entry in sorted(os.scandir(ROOT), key=lambda e: e.name):
    if entry.name in {'.git', 'isolated_files', '__pycache__', '.pytest_cache'}:
        continue
    if entry.is_file():
        active_root_files.append((entry.name, entry.stat().st_size))
    else:
        cnt = 0
        tot = 0
        for r, _, fs in os.walk(entry.path):
            if '__pycache__' in r:
                continue
            for fn in fs:
                cnt += 1
                try:
                    tot += os.path.getsize(os.path.join(r, fn))
                except OSError:
                    pass
        active_top[entry.name] = {'files': cnt, 'bytes': tot}

summary = {
    'moved_total': len(mlog['moved']),
    'skipped_total': len(mlog['skipped']),
    'moved_by_category': cat_counts,
    'active_root_files': active_root_files,
    'active_directories': active_top,
}
with open(os.path.join(ROOT, 'antigravity_files', 'logs', 'post_cleanup_summary.json'), 'w', encoding='utf-8') as f:
    json.dump(summary, f, indent=2)
print(json.dumps(summary, indent=2), flush=True)
