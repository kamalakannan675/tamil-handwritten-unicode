import os
import re
import json
import hashlib
from pathlib import Path

WS = Path(r'D:\Tamil-Handwritten-OCR-Workspace')
OUT_JSON = WS / 'workspace_management' / 'manifests' / 'pre_stage5_workspace_inventory.json'
OUT_MD = WS / 'workspace_management' / 'manifests' / 'pre_stage5_workspace_inventory.md'

TEXT_EXTS = {
    '.py', '.md', '.txt', '.json', '.js', '.css', '.html', '.yml', '.yaml',
    '.sh', '.conf', '.gitignore', '.gitattributes', '.log', '.csv', '.ipynb', ''
}

SECRET_PATTERNS = [
    ('PRIVATE_KEY', re.compile(r'-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----')),
    ('GITHUB_TOKEN', re.compile(r'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b')),
    ('AWS_ACCESS_KEY', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('GOOGLE_API_KEY', re.compile(r'\bAIza[0-9A-Za-z_-]{35}\b')),
    ('GENERIC_SECRET_ASSIGN', re.compile(r'(?i)(?:api_key|secret_key|access_token|auth_token|password|passwd)\s*[:=]\s*["\'][A-Za-z0-9_+/=.-]{12,}["\']')),
]

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()

def classify_file(rel: str):
    rel_posix = rel.replace('\\', '/')
    parts = rel_posix.split('/')
    name = parts[-1]

    # Cache / runtime junk
    if any(part in ('__pycache__', '.pytest_cache') for part in parts) or name.endswith(('.pyc', '.pyo', '.tmp')):
        return 'EXCLUDE', 'Python/pytest cache or temporary file'

    # Explicit root exclusions
    if rel_posix == 'Mini Project PPT Format.ppt':
        return 'EXCLUDE', 'Original college PPT template (excluded from GitHub by user decision; preserved locally)'
    if rel_posix == 'sample documents send from clg side.zip':
        return 'EXCLUDE', 'Third-party college reference archive (excluded by user policy; preserved locally)'
    if rel_posix == 'documentation that my friend completed fully.zip':
        return 'EXCLUDE', 'Third-party friend project archive (excluded by user policy; preserved locally)'

    # isolated_files exclusions
    if rel_posix == 'isolated_files/old_exports/Tamil_OCR_Kaggle_Training_Package.zip':
        return 'EXCLUDE', 'Kaggle training package ZIP (excluded from GitHub by user decision; preserved locally)'

    # Inner Tamil-Handwritten-OCR exclusions
    if rel_posix.startswith('Tamil-Handwritten-OCR/tests/fixtures/real_world_600dpi/'):
        return 'EXCLUDE', 'Private benchmark archives and ground truth fixtures (excluded by policy)'
    if rel_posix == 'Tamil-Handwritten-OCR/datasets/tamil_word_dataset.zip':
        return 'EXCLUDE', 'Training dataset archive (awaiting manual copy; excluded from GitHub)'
    if rel_posix.startswith('Tamil-Handwritten-OCR/isolated_files/'):
        return 'EXCLUDE', 'Inner ignored isolated_files placeholder'
    if rel_posix.startswith('Tamil-Handwritten-OCR/outputs/verification/'):
        # Preserve tracked verification assets; note ocr_verification_report.json and val_crops are tracked in 27239937
        return 'INCLUDE', 'Tracked inner verification fixture'

    # Everything under antigravity_files/, isolated_files/, workspace_management/, Tamil-Handwritten-OCR/, and root AGENTS.md
    if parts[0] == 'antigravity_files':
        return 'INCLUDE', 'Legitimate Antigravity workspace artifact (explicitly required in full)'
    if parts[0] == 'isolated_files':
        return 'INCLUDE', 'Legitimate project isolation archive record'
    if parts[0] == 'workspace_management':
        return 'INCLUDE', 'Workspace governance, manifests, and release records'
    if parts[0] == 'Tamil-Handwritten-OCR':
        return 'INCLUDE', 'Active application, model asset, sample, or documentation'
    if rel_posix in ('AGENTS.md', '.gitignore', '.gitattributes'):
        return 'INCLUDE', 'Root workspace configuration / instructions'

    return 'REVIEW', 'Unclassified root item'

def area_of(rel_posix: str) -> str:
    top = rel_posix.split('/')[0]
    if top in ('Tamil-Handwritten-OCR', 'antigravity_files', 'isolated_files', 'workspace_management'):
        return top
    return 'workspace_root'

inventory = {
    'Tamil-Handwritten-OCR': [],
    'antigravity_files': [],
    'isolated_files': [],
    'workspace_management': [],
    'workspace_root': [],
}
security_findings = []
large_included = []
scanned_text_files = 0

for root, dirs, files in os.walk(WS):
    # Skip .git internals
    if '.git' in dirs:
        dirs.remove('.git')
    dirs.sort()
    files.sort()
    for fname in files:
        fpath = Path(root) / fname
        rel = fpath.relative_to(WS).as_posix()
        size = fpath.stat().st_size
        ext = fpath.suffix.lower()
        decision, reason = classify_file(rel)

        # Compute SHA-256 for non-cache files
        fhash = sha256_file(fpath) if decision != 'EXCLUDE' or rel in (
            'Mini Project PPT Format.ppt',
            'isolated_files/old_exports/Tamil_OCR_Kaggle_Training_Package.zip'
        ) else None

        entry = {
            'path': rel,
            'size': size,
            'ext': ext or '(none)',
            'sha256': fhash,
            'decision': decision,
            'reason': reason,
        }
        inventory[area_of(rel)].append(entry)

        if decision == 'INCLUDE' and size >= 10 * 1024 * 1024:
            large_included.append({'path': rel, 'size': size})

        # Content-level security scan on included text files (skip generated_scripts regex definitions false positive? We'll filter self-script later or report accurately)
        if decision == 'INCLUDE' and ext in TEXT_EXTS and size <= 5 * 1024 * 1024:
            scanned_text_files += 1
            try:
                content = fpath.read_text(encoding='utf-8', errors='replace')
            except Exception:
                continue
            for label, pat in SECRET_PATTERNS:
                m = pat.search(content)
                if m:
                    line_no = content[:m.start()].count('\n') + 1
                    security_findings.append({
                        'path': rel,
                        'line': line_no,
                        'pattern': label,
                    })

summary = {}
for area, items in inventory.items():
    inc = [x for x in items if x['decision'] == 'INCLUDE']
    exc = [x for x in items if x['decision'] == 'EXCLUDE']
    rev = [x for x in items if x['decision'] == 'REVIEW']
    summary[area] = {
        'total_files': len(items),
        'included_count': len(inc),
        'included_bytes': sum(x['size'] for x in inc),
        'excluded_count': len(exc),
        'excluded_bytes': sum(x['size'] for x in exc),
        'review_count': len(rev),
    }

slide_previews = [x for x in inventory['antigravity_files'] if x['path'].startswith('antigravity_files/presentations/slide_previews/') and x['decision'] == 'INCLUDE']

result = {
    'summary': summary,
    'slide_previews_included_count': len(slide_previews),
    'scanned_text_files_count': scanned_text_files,
    'security_findings': security_findings,
    'large_included_files_ge_10mb': large_included,
    'inventory': inventory,
}

OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
OUT_JSON.write_text(json.dumps(result, indent=2), encoding='utf-8')

lines = ['# Pre-Migration Workspace Inventory & Security Scan (Stage 5)', '']
lines.append(f'- **Text Files Content-Scanned for Secrets:** `{scanned_text_files}`')
lines.append(f'- **Secret Pattern Matches:** `{len(security_findings)}`')
lines.append(f'- **Slide Preview PNGs Accounted For:** `{len(slide_previews)}` / 23')
lines.append('')
lines.append('## Area Summary')
lines.append('| Area | Included Files | Included MB | Excluded Files | Excluded MB | Review |')
lines.append('|---|---:|---:|---:|---:|---:|')
for area, s in summary.items():
    lines.append(f"| `{area}` | {s['included_count']} | {s['included_bytes']/(1024*1024):.2f} | {s['excluded_count']} | {s['excluded_bytes']/(1024*1024):.2f} | {s['review_count']} |")
lines.append('')
if security_findings:
    lines.append('## Secret Pattern Findings (Inspect)')
    for sf in security_findings:
        lines.append(f"- `{sf['path']}` line {sf['line']}: `{sf['pattern']}`")
    lines.append('')
lines.append('## Excluded Items')
for area, items in inventory.items():
    for x in items:
        if x['decision'] != 'INCLUDE':
            lines.append(f"- `{x['path']}` ({x['size']:,} B) — **{x['decision']}**: {x['reason']}")

OUT_MD.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(json.dumps({
    'summary': summary,
    'slide_previews': len(slide_previews),
    'scanned_text_files': scanned_text_files,
    'security_findings': security_findings,
    'large_included': large_included,
}, indent=2))
