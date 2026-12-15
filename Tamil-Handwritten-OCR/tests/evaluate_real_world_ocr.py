"""
evaluate_real_world_ocr.py - Reproducible Ground-Truth CER / WER Evaluation for M1 Tamil OCR.

Evaluates recognized Tamil Unicode text (either pre-exported TXT files from an
archive/directory or live M1 OCR runs on scanned page images) against manually
transcribed reference files without altering handwritten reference spelling.

Usage:
    python tests/evaluate_real_world_ocr.py
    python tests/evaluate_real_world_ocr.py --run-live
"""

import argparse
import json
import os
import re
import sys
import unicodedata
import zipfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

DEFAULT_ZIP_PATH = os.path.join(
    ROOT_DIR, 'tests', 'fixtures', 'real_world_600dpi', 'Full_page_sample_test_new.zip'
)
DEFAULT_GT_DIR = os.path.join(
    ROOT_DIR, 'tests', 'fixtures', 'real_world_600dpi', 'ground_truth'
)
DEFAULT_REPORT_DIR = os.path.join(ROOT_DIR, 'reports', 'verification')
SAMPLE_IDS = [1, 2, 3, 4]

_PUNCT_STRIP_RE = re.compile(r'[.,?!:;"\'()\-\u201c\u201d\u2018\u2019\u2026]+')


def levenshtein_distance(ref: Sequence[Any], hyp: Sequence[Any]) -> int:
    """Compute exact Wagner-Fischer Levenshtein edit distance (sub + del + ins)."""
    n, m = len(ref), len(hyp)
    if n == 0:
        return m
    if m == 0:
        return n
    dp = list(range(m + 1))
    for i in range(1, n + 1):
        prev = dp[0]
        dp[0] = i
        r_i = ref[i - 1]
        for j in range(1, m + 1):
            cur = dp[j]
            cost = 0 if r_i == hyp[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = cur
    return dp[m]


def normalize_raw_nfc(text: str) -> str:
    """Apply canonical Unicode NFC normalization and LF line endings only."""
    return unicodedata.normalize('NFC', (text or '').replace('\r\n', '\n').replace('\r', '\n')).strip('\n')


def normalize_for_eval(text: str, strip_punctuation: bool = False) -> str:
    """
    Documented Tamil-aware evaluation normalization:
    - Converts CRLF/CR to LF and applies Unicode NFC so canonically equivalent
      combining sequences compare identically.
    - Collapses repeated inline whitespace per non-empty line without touching
      Tamil graphemes, pulli marks, vowel signs, or handwritten spellings.
    - Optionally strips sentence/quote punctuation for punctuation-insensitive metrics.
    """
    nfc = unicodedata.normalize('NFC', (text or '').replace('\r\n', '\n').replace('\r', '\n'))
    if strip_punctuation:
        nfc = _PUNCT_STRIP_RE.sub(' ', nfc)
    lines = [' '.join(line.split()) for line in nfc.split('\n')]
    return '\n'.join(line for line in lines if line)


def compute_cer(reference: str, hypothesis: str) -> Dict[str, Any]:
    """Calculate Character Error Rate = edits / len(reference) over Unicode codepoints."""
    n = len(reference)
    edits = levenshtein_distance(reference, hypothesis)
    if n == 0:
        return {'edits': edits, 'ref_len': 0, 'cer': None, 'status': 'empty_reference'}
    return {'edits': edits, 'ref_len': n, 'cer': round(edits / n, 6), 'status': 'ok'}


def compute_wer(reference: str, hypothesis: str) -> Dict[str, Any]:
    """Calculate Word Error Rate = word_edits / len(reference.split())."""
    ref_words = reference.split()
    hyp_words = hypothesis.split()
    n = len(ref_words)
    edits = levenshtein_distance(ref_words, hyp_words)
    if n == 0:
        return {'edits': edits, 'ref_len': 0, 'wer': None, 'status': 'empty_reference'}
    return {'edits': edits, 'ref_len': n, 'wer': round(edits / n, 6), 'status': 'ok'}


def evaluate_sample_pair(sample_name: str, gt_text: str, hyp_text: str) -> Dict[str, Any]:
    """Compute raw NFC, normalized punctuation-sensitive, and punctuation-insensitive metrics."""
    raw_ref = normalize_raw_nfc(gt_text)
    raw_hyp = normalize_raw_nfc(hyp_text)
    raw_cer_info = compute_cer(raw_ref, raw_hyp)

    norm_ref = normalize_for_eval(gt_text, strip_punctuation=False)
    norm_hyp = normalize_for_eval(hyp_text, strip_punctuation=False)
    cer_info = compute_cer(norm_ref, norm_hyp)
    wer_info = compute_wer(norm_ref, norm_hyp)

    nopunct_ref = normalize_for_eval(gt_text, strip_punctuation=True)
    nopunct_hyp = normalize_for_eval(hyp_text, strip_punctuation=True)
    nopunct_cer_info = compute_cer(nopunct_ref, nopunct_hyp)
    nopunct_wer_info = compute_wer(nopunct_ref, nopunct_hyp)

    return {
        'sample': sample_name,
        'status': 'evaluated' if cer_info['status'] == 'ok' else cer_info['status'],
        'raw_nfc': raw_cer_info,
        'normalized': {
            'char_edits': cer_info['edits'],
            'ref_chars': cer_info['ref_len'],
            'cer': cer_info['cer'],
            'word_edits': wer_info['edits'],
            'ref_words': wer_info['ref_len'],
            'wer': wer_info['wer'],
        },
        'punctuation_insensitive': {
            'char_edits': nopunct_cer_info['edits'],
            'ref_chars': nopunct_cer_info['ref_len'],
            'cer': nopunct_cer_info['cer'],
            'word_edits': nopunct_wer_info['edits'],
            'ref_words': nopunct_wer_info['ref_len'],
            'wer': nopunct_wer_info['wer'],
        },
    }


def _load_hypotheses_from_zip(zip_path: str, sample_ids: Sequence[int]) -> Dict[int, Dict[str, Any]]:
    outputs: Dict[int, Dict[str, Any]] = {}
    if not zip_path or not os.path.exists(zip_path):
        for sid in sample_ids:
            outputs[sid] = {'text': None, 'source': None, 'error': f"Archive not found: {zip_path}"}
        return outputs

    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        for sid in sample_ids:
            member = f"Full_page_sample_{sid}/Full_page_sample_{sid}.txt"
            if member not in names:
                outputs[sid] = {'text': None, 'source': member, 'error': f"Missing OCR TXT entry: {member}"}
            else:
                outputs[sid] = {
                    'text': zf.read(member).decode('utf-8'),
                    'source': f"{os.path.basename(zip_path)}:{member}",
                    'error': None,
                }
    return outputs


def _load_hypotheses_from_dir(results_dir: str, sample_ids: Sequence[int]) -> Dict[int, Dict[str, Any]]:
    outputs: Dict[int, Dict[str, Any]] = {}
    for sid in sample_ids:
        candidates = [
            os.path.join(results_dir, f"Full_page_sample_{sid}.txt"),
            os.path.join(results_dir, f"Full_page_sample_{sid}", f"Full_page_sample_{sid}.txt"),
            os.path.join(results_dir, f"sample_{sid}.txt"),
        ]
        found = next((p for p in candidates if os.path.isfile(p)), None)
        if not found:
            outputs[sid] = {'text': None, 'source': None, 'error': f"Missing OCR output TXT for sample {sid} in {results_dir}"}
        else:
            with open(found, encoding='utf-8') as f:
                outputs[sid] = {'text': f.read(), 'source': found, 'error': None}
    return outputs


def _run_live_hypotheses(zip_path: str, sample_ids: Sequence[int]) -> Dict[int, Dict[str, Any]]:
    from app.main import _decode_and_prepare_image_with_meta, get_full_page_ocr_engine

    outputs: Dict[int, Dict[str, Any]] = {}
    if not zip_path or not os.path.exists(zip_path):
        for sid in sample_ids:
            outputs[sid] = {'text': None, 'source': None, 'error': f"Archive not found: {zip_path}"}
        return outputs

    engine = get_full_page_ocr_engine()
    if engine is None:
        for sid in sample_ids:
            outputs[sid] = {'text': None, 'source': None, 'error': 'M1 OCR engine could not be initialized'}
        return outputs

    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        for sid in sample_ids:
            member = f"Full_page_sample_{sid}/Full_page_sample_{sid}.jpg"
            if member not in names:
                outputs[sid] = {'text': None, 'source': member, 'error': f"Missing JPEG image: {member}"}
                continue
            pil_img = None
            try:
                img_bytes = zf.read(member)
                pil_img, _, _, opt_meta = _decode_and_prepare_image_with_meta(img_bytes)
                res = engine.process_document(pil_img)
                text = res.get('enhanced_text') if isinstance(res.get('enhanced_text'), str) else res.get('full_text', '')
                outputs[sid] = {
                    'text': text,
                    'source': f"live_m1:{member}",
                    'error': None,
                    'total_lines': res.get('total_lines'),
                    'total_words': res.get('total_words'),
                    'image_optimization': opt_meta,
                }
            except Exception as exc:
                outputs[sid] = {'text': None, 'source': member, 'error': str(exc)}
            finally:
                if pil_img is not None:
                    pil_img.close()
    return outputs


def _aggregate_overall(sample_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    evaluated = [r for r in sample_results if r.get('status') == 'evaluated']
    if not evaluated:
        return {'status': 'no_evaluated_samples', 'evaluated_count': 0}

    def _sum_ratio(section: str, edit_key: str, ref_key: str) -> Tuple[int, int, Optional[float]]:
        edits = sum(r[section][edit_key] for r in evaluated)
        refs = sum(r[section][ref_key] for r in evaluated)
        return edits, refs, (round(edits / refs, 6) if refs > 0 else None)

    raw_e, raw_n, raw_cer = _sum_ratio('raw_nfc', 'edits', 'ref_len')
    ce, cn, cer = _sum_ratio('normalized', 'char_edits', 'ref_chars')
    we, wn, wer = _sum_ratio('normalized', 'word_edits', 'ref_words')
    nce, ncn, np_cer = _sum_ratio('punctuation_insensitive', 'char_edits', 'ref_chars')
    nwe, nwn, np_wer = _sum_ratio('punctuation_insensitive', 'word_edits', 'ref_words')

    return {
        'status': 'ok',
        'evaluated_count': len(evaluated),
        'missing_count': len(sample_results) - len(evaluated),
        'raw_nfc': {'edits': raw_e, 'ref_len': raw_n, 'cer': raw_cer},
        'normalized': {
            'char_edits': ce, 'ref_chars': cn, 'cer': cer,
            'word_edits': we, 'ref_words': wn, 'wer': wer,
        },
        'punctuation_insensitive': {
            'char_edits': nce, 'ref_chars': ncn, 'cer': np_cer,
            'word_edits': nwe, 'ref_words': nwn, 'wer': np_wer,
        },
    }


def format_markdown_report(report: Dict[str, Any]) -> str:
    """Format reproducible evaluation metrics into clean GitHub-flavored Markdown."""
    lines = [
        "# Real-World 600 DPI Handwritten Tamil OCR Evaluation",
        "",
        f"- **Source Mode:** `{report['mode']}`",
        f"- **Ground Truth Directory:** `{report['gt_dir']}`",
        f"- **Normalization:** {report['methodology']['normalization']}",
        f"- **Formulas:** `CER = (S + D + I) / N`, `WER = (wS + wD + wI) / M` (micro-averaged across reference totals).",
        "",
        "## Per-Sample & Overall Results",
        "",
        "| Sample | Status | Raw NFC CER | Norm CER | Norm WER | No-Punct CER | No-Punct WER | Ref Chars / Words |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in report['samples']:
        if r.get('status') != 'evaluated':
            lines.append(f"| {r['sample']} | `{r.get('status')}` ({r.get('error', 'missing')}) | - | - | - | - | - | - |")
            continue
        raw_c = f"{r['raw_nfc']['cer'] * 100:.2f}%" if r['raw_nfc']['cer'] is not None else "N/A"
        nc = r['normalized']
        pc = r['punctuation_insensitive']
        lines.append(
            f"| {r['sample']} | `evaluated` | {raw_c} | "
            f"{nc['cer'] * 100:.2f}% ({nc['char_edits']}/{nc['ref_chars']}) | "
            f"{nc['wer'] * 100:.2f}% ({nc['word_edits']}/{nc['ref_words']}) | "
            f"{pc['cer'] * 100:.2f}% | {pc['wer'] * 100:.2f}% | "
            f"{nc['ref_chars']} / {nc['ref_words']} |"
        )

    ov = report['overall']
    if ov.get('status') == 'ok':
        nc = ov['normalized']
        pc = ov['punctuation_insensitive']
        lines.append(
            f"| **Overall** | `{ov['evaluated_count']}/{ov['evaluated_count'] + ov['missing_count']}` | "
            f"{ov['raw_nfc']['cer'] * 100:.2f}% | "
            f"**{nc['cer'] * 100:.2f}%** ({nc['char_edits']}/{nc['ref_chars']}) | "
            f"**{nc['wer'] * 100:.2f}%** ({nc['word_edits']}/{nc['ref_words']}) | "
            f"{pc['cer'] * 100:.2f}% | {pc['wer'] * 100:.2f}% | "
            f"{nc['ref_chars']} / {nc['ref_words']} |"
        )
    lines.append("")
    return "\n".join(lines)


def evaluate_real_world_ocr(
    gt_dir: str = DEFAULT_GT_DIR,
    zip_path: Optional[str] = DEFAULT_ZIP_PATH,
    results_dir: Optional[str] = None,
    run_live: bool = False,
    output_dir: Optional[str] = DEFAULT_REPORT_DIR,
    sample_ids: Sequence[int] = SAMPLE_IDS,
) -> Dict[str, Any]:
    """Run deterministic real-world OCR CER/WER evaluation and optionally write JSON/MD reports."""
    if run_live:
        mode = 'live_m1'
        hypotheses = _run_live_hypotheses(zip_path or DEFAULT_ZIP_PATH, sample_ids)
    elif results_dir:
        mode = 'results_dir'
        hypotheses = _load_hypotheses_from_dir(results_dir, sample_ids)
    else:
        mode = 'archive_txt'
        hypotheses = _load_hypotheses_from_zip(zip_path or DEFAULT_ZIP_PATH, sample_ids)

    sample_results: List[Dict[str, Any]] = []
    for sid in sample_ids:
        sample_name = f"Sample {sid}"
        gt_file = os.path.join(gt_dir, f"gt_sample_{sid}.txt")
        if not os.path.isfile(gt_file):
            sample_results.append({
                'sample': sample_name,
                'status': 'missing_ground_truth',
                'error': f"Ground-truth file not found: gt_sample_{sid}.txt",
            })
            continue

        with open(gt_file, encoding='utf-8') as f:
            gt_text = f.read()

        hyp_entry = hypotheses.get(sid, {})
        hyp_text = hyp_entry.get('text')
        if hyp_text is None:
            sample_results.append({
                'sample': sample_name,
                'status': 'missing_hypothesis',
                'error': hyp_entry.get('error', 'Missing OCR output'),
            })
            continue

        metrics = evaluate_sample_pair(sample_name, gt_text, hyp_text)
        metrics['source'] = hyp_entry.get('source')
        if 'total_lines' in hyp_entry:
            metrics['total_lines'] = hyp_entry['total_lines']
            metrics['total_words'] = hyp_entry['total_words']
        sample_results.append(metrics)

    report = {
        'mode': mode,
        'gt_dir': gt_dir,
        'zip_path': zip_path,
        'results_dir': results_dir,
        'methodology': {
            'normalization': (
                "Unicode NFC + LF line-endings; raw_nfc compares exact lines, normalized collapses "
                "repeated inline whitespace and blank lines while keeping punctuation sensitive; "
                "punctuation_insensitive strips [.,?!:;\"'()-\\u201c\\u201d\\u2018\\u2019\\u2026]. "
                "Handwritten spellings in ground truth are preserved untouched."
            ),
            'cer_formula': '(substitutions + deletions + insertions) / len(reference_chars)',
            'wer_formula': '(word_substitutions + word_deletions + word_insertions) / len(reference_words)',
            'empty_reference_handling': 'Returns null rate with status=empty_reference when denominator N=0.',
        },
        'samples': sample_results,
        'overall': _aggregate_overall(sample_results),
    }

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        json_path = os.path.join(output_dir, 'real_world_ocr_evaluation.json')
        md_path = os.path.join(output_dir, 'real_world_ocr_evaluation.md')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(format_markdown_report(report))

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description='Evaluate M1 Tamil OCR against real-world 600 DPI ground truth.')
    parser.add_argument('--gt-dir', default=DEFAULT_GT_DIR, help='Directory containing gt_sample_1..4.txt')
    parser.add_argument('--zip-path', default=DEFAULT_ZIP_PATH, help='ZIP archive containing images or OCR TXT outputs')
    parser.add_argument('--results-dir', default=None, help='Optional directory containing extracted OCR TXT files')
    parser.add_argument('--run-live', action='store_true', help='Run live M1 OCR inference over JPEGs in --zip-path')
    parser.add_argument('--output-dir', default=DEFAULT_REPORT_DIR, help='Directory for JSON and Markdown reports')
    args = parser.parse_args()

    report = evaluate_real_world_ocr(
        gt_dir=args.gt_dir,
        zip_path=args.zip_path,
        results_dir=args.results_dir,
        run_live=args.run_live,
        output_dir=args.output_dir,
    )
    print(format_markdown_report(report))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
