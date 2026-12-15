"""
analyze_errors.py - Quantitative Error Categorization, Confusion Analysis & M1 Checkpoint Comparison.

Runs full-page M1 evaluation across all 4 held-out 600 DPI scans and all 10
locally verified validation word crops for:
  1. Production checkpoint: checkpoints/crnn/best_model_finetuned_inference_only.pt (Epoch 6)
  2. Base checkpoint: checkpoints/crnn/best_model.pt (Epoch 21)

Classifies discrepancies into:
  A. Character recognition errors
  B. Segmentation errors (word split/merge/missing/adjacent intrusion)
  C. Unicode conversion errors (anomalies / double pulli / NFC mismatches)
  D. Punctuation errors (Stage-A visual detection & Stage-B restoration)
"""

import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import zipfile
from collections import Counter
from typing import Any, Dict, List, Tuple

from PIL import Image

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app.main import _decode_and_prepare_image_with_meta
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from tests.evaluate_real_world_ocr import (
    evaluate_sample_pair,
    normalize_for_eval,
)

EXP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PUNCT_ONLY_RE = re.compile(r'^[.,?!:;"\'()\-\u201c\u201d\u2018\u2019\u2026]+$')
PUNCT_STRIP_RE = re.compile(r'[.,?!:;"\'()\-\u201c\u201d\u2018\u2019\u2026]+')


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def align_sequences(ref: List[str], hyp: List[str]) -> List[Tuple[str, str, str]]:
    """Return DP alignment operations: ('equal'|'sub'|'del'|'ins', ref_tok, hyp_tok)."""
    n, m = len(ref), len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    bp = [[''] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i
        bp[i][0] = 'del'
    for j in range(1, m + 1):
        dp[0][j] = j
        bp[0][j] = 'ins'

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            c_sub = dp[i - 1][j - 1] + cost
            c_del = dp[i - 1][j] + 1
            c_ins = dp[i][j - 1] + 1
            best = min(c_sub, c_del, c_ins)
            dp[i][j] = best
            if best == c_sub:
                bp[i][j] = 'equal' if cost == 0 else 'sub'
            elif best == c_del:
                bp[i][j] = 'del'
            else:
                bp[i][j] = 'ins'

    ops: List[Tuple[str, str, str]] = []
    i, j = n, m
    while i > 0 or j > 0:
        act = bp[i][j]
        if act in ('equal', 'sub'):
            ops.append((act, ref[i - 1], hyp[j - 1]))
            i -= 1
            j -= 1
        elif act == 'del':
            ops.append(('del', ref[i - 1], ''))
            i -= 1
        else:
            ops.append(('ins', '', hyp[j - 1]))
            j -= 1
    ops.reverse()
    return ops


def _strip_punct(s: str) -> str:
    return PUNCT_STRIP_RE.sub('', s)


def _norm_quote(s: str) -> str:
    return s.replace('\u201c', '"').replace('\u201d', '"').replace('\u2018', "'").replace('\u2019', "'")


def classify_word_discrepancies(
    gt_text: str,
    orig_text: str,
    enh_text: str,
    unicode_anomalies: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Align GT lines/words against enhanced OCR words and classify discrepancies into:
      A. Character recognition errors
      B. Segmentation errors (word splits / merges / missing or spurious standalone tokens)
      C. Unicode conversion errors (structural anomalies / NFC diffs / duplicate virama)
      D. Punctuation errors (differences explained purely by punctuation or quote normalization)
    """
    gt_norm = normalize_for_eval(gt_text)
    enh_norm = normalize_for_eval(enh_text)
    gt_words = gt_norm.split()
    enh_words = enh_norm.split()
    raw_ops = align_sequences(gt_words, enh_words)

    categories = Counter()
    examples: List[Dict[str, Any]] = []
    char_confusions = Counter()

    idx = 0
    while idx < len(raw_ops):
        op, rw, hw = raw_ops[idx]
        if op == 'equal':
            idx += 1
            continue

        # Detect 1 GT word split into 2+ OCR tokens (e.g. 'மகிழ்ச்சி' -> 'மகிழ்ச்' + 'சி')
        if (
            op == 'sub'
            and idx + 1 < len(raw_ops)
            and raw_ops[idx + 1][0] == 'ins'
            and _strip_punct(rw) == _strip_punct(hw + raw_ops[idx + 1][2])
        ):
            categories['B_segmentation_word_split'] += 1
            examples.append({'category': 'B_segmentation', 'subkind': 'word_split', 'gt': rw, 'hyp': f"{hw} {raw_ops[idx + 1][2]}"})
            idx += 2
            continue

        if (
            op == 'sub'
            and idx + 1 < len(raw_ops)
            and raw_ops[idx + 1][0] == 'ins'
            and len(_strip_punct(hw + raw_ops[idx + 1][2])) >= 3
            and sum(c == c2 for c, c2 in zip(_strip_punct(rw), _strip_punct(hw + raw_ops[idx + 1][2]))) >= max(2, len(_strip_punct(rw)) // 2)
        ):
            combined_h = f"{hw} {raw_ops[idx + 1][2]}"
            categories['B_segmentation_word_split_with_char_err'] += 1
            examples.append({'category': 'B_segmentation', 'subkind': 'word_split+char', 'gt': rw, 'hyp': combined_h})
            idx += 2
            continue

        # Detect 2 GT words merged into 1 OCR token (e.g. 'மழை' + 'பெய்தது' -> 'பழைெய்ககு')
        if (
            op == 'sub'
            and idx + 1 < len(raw_ops)
            and raw_ops[idx + 1][0] == 'del'
            and len(_strip_punct(hw)) > max(len(_strip_punct(rw)), len(_strip_punct(raw_ops[idx + 1][1]))) + 1
        ):
            merged_gt = f"{rw} {raw_ops[idx + 1][1]}"
            categories['B_segmentation_word_merge'] += 1
            examples.append({'category': 'B_segmentation', 'subkind': 'word_merge', 'gt': merged_gt, 'hyp': hw})
            idx += 2
            continue

        # Hyphen standalone '- கமலகண்ணன்' vs '-கமலகண்ணன்'
        if op == 'sub' and hw == '-' and idx + 1 < len(raw_ops) and raw_ops[idx + 1][0] == 'ins':
            combined = '-' + raw_ops[idx + 1][2]
            if _strip_punct(combined) == _strip_punct(rw):
                categories['B_segmentation_hyphen_split'] += 1
                examples.append({'category': 'B_segmentation', 'subkind': 'hyphen_split', 'gt': rw, 'hyp': f"- {raw_ops[idx + 1][2]}"})
                idx += 2
                continue

        # Pure punctuation mismatch on matching Tamil stem (e.g. 'அவனிடம்' vs 'அவனிடம்.')
        if op == 'sub':
            if _norm_quote(rw) == _norm_quote(hw):
                categories['D_punctuation_quote_glyph_style'] += 1
                examples.append({'category': 'D_punctuation', 'subkind': 'quote_style', 'gt': rw, 'hyp': hw})
                idx += 1
                continue
            if _strip_punct(rw) == _strip_punct(hw):
                categories['D_punctuation_token'] += 1
                examples.append({'category': 'D_punctuation', 'subkind': 'punct_diff', 'gt': rw, 'hyp': hw})
                idx += 1
                continue

            # Check if only Unicode combining/double virama differs
            rw_clean = rw.replace('\u0bcd\u0bcd', '\u0bcd')
            hw_clean = hw.replace('\u0bcd\u0bcd', '\u0bcd')
            if rw != hw and _strip_punct(rw_clean) == _strip_punct(hw_clean):
                categories['C_unicode_double_virama'] += 1
                examples.append({'category': 'C_unicode', 'subkind': 'double_virama', 'gt': rw, 'hyp': hw})
                idx += 1
                continue

            categories['A_character_recognition'] += 1
            # Character alignment on stripped stems for confusion pairs
            c_ops = align_sequences(list(_strip_punct(rw)), list(_strip_punct(hw)))
            for cop, rc, hc in c_ops:
                if cop == 'sub':
                    char_confusions[(rc, hc)] += 1
                elif cop == 'del':
                    char_confusions[(rc, '<DEL>')] += 1
                elif cop == 'ins':
                    char_confusions[('<INS>', hc)] += 1
            examples.append({'category': 'A_recognition', 'subkind': 'char_sub_or_edit', 'gt': rw, 'hyp': hw})
            idx += 1
            continue

        if op == 'del':
            categories['B_segmentation_missing_word'] += 1
            examples.append({'category': 'B_segmentation', 'subkind': 'missing_word', 'gt': rw, 'hyp': ''})
        elif op == 'ins':
            if PUNCT_ONLY_RE.match(hw):
                categories['D_punctuation_spurious_token'] += 1
            else:
                categories['B_segmentation_spurious_word'] += 1
            examples.append({'category': 'B_segmentation', 'subkind': 'spurious_token', 'gt': '', 'hyp': hw})
        idx += 1

    # Unicode validator count across original & enhanced outputs
    if unicode_anomalies:
        categories['C_unicode_validator_flags'] += len(unicode_anomalies)

    # Check Stage-B punctuation deltas relative to original_text
    orig_metrics = evaluate_sample_pair('orig', gt_text, orig_text)
    enh_metrics = evaluate_sample_pair('enh', gt_text, enh_text)

    return {
        'category_counts': dict(categories),
        'word_alignment': raw_ops,
        'examples': examples,
        'char_confusions': {f"{a}->{b}": cnt for (a, b), cnt in char_confusions.most_common()},
        'orig_cer': orig_metrics['normalized']['cer'],
        'orig_wer': orig_metrics['normalized']['wer'],
        'enh_cer': enh_metrics['normalized']['cer'],
        'enh_wer': enh_metrics['normalized']['wer'],
    }


def evaluate_model_suite(model_label: str, ckpt_path: str, vocab_path: str) -> Dict[str, Any]:
    t_load0 = time.perf_counter()
    engine = TamilFullPageOCR(
        checkpoint_path=ckpt_path,
        vocab_path=vocab_path,
        device='cpu',
        enhanced_segmentation=True,
        enhanced_preprocessing=True,
    )
    model_load_s = round(time.perf_counter() - t_load0, 3)

    rw_zip = os.path.join(ROOT_DIR, 'tests', 'fixtures', 'real_world_600dpi', 'Full_page_sample_test_newest.zip')
    gt_dir = os.path.join(ROOT_DIR, 'tests', 'fixtures', 'real_world_600dpi', 'ground_truth')
    val_rep_path = os.path.join(ROOT_DIR, 'outputs', 'verification', 'ocr_verification_report.json')
    val_crops_dir = os.path.join(ROOT_DIR, 'outputs', 'verification', 'val_crops')

    page_results: List[Dict[str, Any]] = []
    agg_confusions = Counter()
    agg_cats = Counter()

    with zipfile.ZipFile(rw_zip) as zf:
        for sid in (1, 2, 3, 4):
            jpg_bytes = zf.read(f"Full_page_sample_{sid}/Full_page_sample_{sid}.jpg")
            with open(os.path.join(gt_dir, f"gt_sample_{sid}.txt"), encoding='utf-8') as f:
                gt_text = f.read()

            t_pre0 = time.perf_counter()
            pil_img, _, _, opt_meta = _decode_and_prepare_image_with_meta(jpg_bytes)
            pre_s = time.perf_counter() - t_pre0
            try:
                t_ocr0 = time.perf_counter()
                doc_res = engine.process_document(pil_img)
                ocr_s = time.perf_counter() - t_ocr0
            finally:
                pil_img.close()

            orig_text = doc_res.get('original_text', doc_res.get('full_text', ''))
            enh_text = doc_res.get('enhanced_text', orig_text)
            anomalies = validate_tamil_unicode_sequence(enh_text)

            m_orig = evaluate_sample_pair(f"Sample {sid} (original)", gt_text, orig_text)
            m_enh = evaluate_sample_pair(f"Sample {sid} (enhanced)", gt_text, enh_text)
            classified = classify_word_discrepancies(gt_text, orig_text, enh_text, anomalies)

            for k, v in classified['char_confusions'].items():
                agg_confusions[k] += v
            for k, v in classified['category_counts'].items():
                agg_cats[k] += v

            page_results.append({
                'sample_id': sid,
                'total_lines': doc_res.get('total_lines', 0),
                'total_words': doc_res.get('total_words', 0),
                'preprocess_sec': round(pre_s, 3),
                'ocr_sec': round(ocr_s, 3),
                'total_sec': round(pre_s + ocr_s, 3),
                'image_optimization': opt_meta,
                'gt_text': gt_text,
                'original_text': orig_text,
                'enhanced_text': enh_text,
                'unicode_anomalies': anomalies,
                'punctuation_restoration': doc_res.get('punctuation_restoration', {}),
                'metrics_original': m_orig,
                'metrics_enhanced': m_enh,
                'classification': classified,
            })

    # Overall micro-averaged metrics across all 4 pages
    tot_ce = sum(p['metrics_enhanced']['normalized']['char_edits'] for p in page_results)
    tot_cn = sum(p['metrics_enhanced']['normalized']['ref_chars'] for p in page_results)
    tot_we = sum(p['metrics_enhanced']['normalized']['word_edits'] for p in page_results)
    tot_wn = sum(p['metrics_enhanced']['normalized']['ref_words'] for p in page_results)
    tot_raw_e = sum(p['metrics_enhanced']['raw_nfc']['edits'] for p in page_results)
    tot_raw_n = sum(p['metrics_enhanced']['raw_nfc']['ref_len'] for p in page_results)
    tot_np_ce = sum(p['metrics_enhanced']['punctuation_insensitive']['char_edits'] for p in page_results)
    tot_np_cn = sum(p['metrics_enhanced']['punctuation_insensitive']['ref_chars'] for p in page_results)
    tot_np_we = sum(p['metrics_enhanced']['punctuation_insensitive']['word_edits'] for p in page_results)
    tot_np_wn = sum(p['metrics_enhanced']['punctuation_insensitive']['ref_words'] for p in page_results)

    tot_orig_ce = sum(p['metrics_original']['normalized']['char_edits'] for p in page_results)
    tot_orig_we = sum(p['metrics_original']['normalized']['word_edits'] for p in page_results)

    # Evaluate the 10 IIIT-INDIC-HW validation word crops
    val_crop_results: List[Dict[str, Any]] = []
    val_ce = val_cn = val_exact = 0
    if os.path.isfile(val_rep_path):
        with open(val_rep_path, encoding='utf-8') as f:
            val_rep = json.load(f)
        for item in val_rep.get('validation_representative_samples', []):
            fpath = os.path.join(val_crops_dir, item['file'])
            if not os.path.isfile(fpath):
                continue
            gt_w = unicodedata.normalize('NFC', item['ground_truth'])
            with Image.open(fpath) as im:
                detailed_w = engine.recognize_word_crop_detailed(im.convert('RGB'))
            pred_w = detailed_w['text']
            min_c = float(detailed_w['confidence']['min_char_prob'])
            m_w = evaluate_sample_pair(item['file'], gt_w, pred_w)
            ce = m_w['normalized']['char_edits']
            cn = m_w['normalized']['ref_chars']
            val_ce += ce
            val_cn += cn
            if gt_w == pred_w:
                val_exact += 1
            val_crop_results.append({
                'file': item['file'],
                'ground_truth': gt_w,
                'prediction': pred_w,
                'exact_match': (gt_w == pred_w),
                'char_edits': ce,
                'ref_chars': cn,
                'min_conf': round(min_c, 4),
            })

    return {
        'model_label': model_label,
        'checkpoint_path': os.path.relpath(ckpt_path, ROOT_DIR),
        'checkpoint_sha256': sha256_file(ckpt_path),
        'vocab_path': os.path.relpath(vocab_path, ROOT_DIR),
        'vocab_sha256': sha256_file(vocab_path),
        'model_load_sec': model_load_s,
        'overall_real_world': {
            'raw_nfc_cer': round(tot_raw_e / max(1, tot_raw_n), 6),
            'original_norm_cer': round(tot_orig_ce / max(1, tot_cn), 6),
            'original_norm_wer': round(tot_orig_we / max(1, tot_wn), 6),
            'enhanced_norm_cer': round(tot_ce / max(1, tot_cn), 6),
            'enhanced_norm_wer': round(tot_we / max(1, tot_wn), 6),
            'punct_insensitive_cer': round(tot_np_ce / max(1, tot_np_cn), 6),
            'punct_insensitive_wer': round(tot_np_we / max(1, tot_np_wn), 6),
            'char_edits': tot_ce,
            'ref_chars': tot_cn,
            'word_edits': tot_we,
            'ref_words': tot_wn,
        },
        'overall_val_crops': {
            'num_samples': len(val_crop_results),
            'exact_match': val_exact,
            'cer': round(val_ce / max(1, val_cn), 6),
            'char_edits': val_ce,
            'ref_chars': val_cn,
        },
        'category_totals': dict(agg_cats),
        'top_char_confusions': dict(agg_confusions.most_common(40)),
        'pages': page_results,
        'val_crops': val_crop_results,
    }


def write_reports(prod_res: Dict[str, Any], base_res: Dict[str, Any]) -> None:
    rep_dir = os.path.join(EXP_DIR, 'reports')
    os.makedirs(rep_dir, exist_ok=True)

    # 1. Baseline Error Analysis Report
    lines = [
        "# Baseline Character-Level, Segmentation, Unicode & Punctuation Error Analysis",
        "",
        f"- **Active Production Model:** `{prod_res['checkpoint_path']}` (SHA-256 `{prod_res['checkpoint_sha256']}`)",
        f"- **Benchmark Archive:** `tests/fixtures/real_world_600dpi/Full_page_sample_test_newest.zip`",
        "",
        "## 1. Independent Baseline Recalculation (Samples 1–4)",
        "",
        "| Sample | Original CER | Enhanced CER | Original WER | Enhanced WER | Raw NFC CER | No-Punct CER | No-Punct WER | Lines | Words |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for p in prod_res['pages']:
        mo = p['metrics_original']['normalized']
        me = p['metrics_enhanced']['normalized']
        npu = p['metrics_enhanced']['punctuation_insensitive']
        rawc = p['metrics_enhanced']['raw_nfc']['cer']
        lines.append(
            f"| Sample {p['sample_id']} | {mo['cer']*100:.2f}% | {me['cer']*100:.2f}% ({me['char_edits']}/{me['ref_chars']}) | "
            f"{mo['wer']*100:.2f}% | {me['wer']*100:.2f}% ({me['word_edits']}/{me['ref_words']}) | "
            f"{rawc*100:.2f}% | {npu['cer']*100:.2f}% | {npu['wer']*100:.2f}% | {p['total_lines']} | {p['total_words']} |"
        )
    ov = prod_res['overall_real_world']
    lines.append(
        f"| **Overall** | {ov['original_norm_cer']*100:.2f}% | **{ov['enhanced_norm_cer']*100:.2f}%** ({ov['char_edits']}/{ov['ref_chars']}) | "
        f"{ov['original_norm_wer']*100:.2f}% | **{ov['enhanced_norm_wer']*100:.2f}%** ({ov['word_edits']}/{ov['ref_words']}) | "
        f"{ov['raw_nfc_cer']*100:.2f}% | {ov['punct_insensitive_cer']*100:.2f}% | {ov['punct_insensitive_wer']*100:.2f}% | - | - |"
    )

    lines.extend([
        "",
        "## 2. Quantified Error Category Breakdown (Production M1)",
        "",
        "| Error Category | Count Across 4 Pages | Notes / Root Evidence |",
        "|---|---:|---|",
    ])
    for k, v in sorted(prod_res['category_totals'].items()):
        lines.append(f"| `{k}` | {v} | Measured via word/char alignment & validator |")

    for p in prod_res['pages']:
        sid = p['sample_id']
        lines.extend([
            "",
            f"## 3.{sid} Sample {sid} Alignment & Error Breakdown",
            f"- **Lines / Words:** {p['total_lines']} lines / {p['total_words']} words",
            f"- **Unicode Validator Flags:** `{len(p['unicode_anomalies'])}` {p['unicode_anomalies'] if p['unicode_anomalies'] else ''}",
            f"- **Category Counts:** `{p['classification']['category_counts']}`",
            "",
            "| Category | Subkind | Ground Truth | Enhanced OCR |",
            "|---|---|---|---|",
        ])
        for ex in p['classification']['examples']:
            lines.append(f"| `{ex['category']}` | `{ex['subkind']}` | `{ex['gt']}` | `{ex['hyp']}` |")

    with open(os.path.join(rep_dir, 'baseline_error_analysis.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    # 2. Character Confusion Report
    clines = [
        "# Tamil Character & Grapheme Confusion Report",
        "",
        f"- **Model:** `{prod_res['checkpoint_path']}`",
        "",
        "## 1. Top Character-Level Confusions Across Held-Out Pages 1–4",
        "| Reference Char | Predicted Char | Count | Classification Hypothesis |",
        "|---|---|---:|---|",
    ]
    for pair, cnt in prod_res['top_char_confusions'].items():
        rc, hc = pair.split('->', 1)
        clines.append(f"| `{rc}` | `{hc}` | {cnt} | Handwriting stroke / CRNN CTC ambiguity |")

    clines.extend([
        "",
        "## 2. IIIT-INDIC-HW Validation Word Crops (10 Local Reference Samples)",
        f"- **Exact Word Match:** `{prod_res['overall_val_crops']['exact_match']}/{prod_res['overall_val_crops']['num_samples']}` "
        f"| **CER:** `{prod_res['overall_val_crops']['cer']*100:.2f}%` ({prod_res['overall_val_crops']['char_edits']}/{prod_res['overall_val_crops']['ref_chars']})",
        "",
        "| File | Ground Truth | Production M1 Prediction | Base Epoch-21 Prediction | Exact (Prod) | Char Edits (Prod) |",
        "|---|---|---|---|---|---:|",
    ])
    base_val_map = {x['file']: x for x in base_res['val_crops']}
    for vc in prod_res['val_crops']:
        bv = base_val_map.get(vc['file'], {})
        clines.append(
            f"| `{vc['file']}` | `{vc['ground_truth']}` | `{vc['prediction']}` | `{bv.get('prediction', '')}` | "
            f"`{vc['exact_match']}` | {vc['char_edits']}/{vc['ref_chars']} |"
        )
    with open(os.path.join(rep_dir, 'character_confusion_report.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(clines))

    # 3. Experiment Comparison & Real-World Regression (Production M1 Epoch 6 vs Base M1 Epoch 21)
    comp = {
        'models_compared': [
            {
                'experiment_id': 'baseline_m1_prod_epoch6',
                'checkpoint_path': prod_res['checkpoint_path'],
                'checkpoint_sha256': prod_res['checkpoint_sha256'],
                'vocab_sha256': prod_res['vocab_sha256'],
                'model_load_sec': prod_res['model_load_sec'],
                'overall_real_world': prod_res['overall_real_world'],
                'overall_val_crops': prod_res['overall_val_crops'],
                'per_page': [
                    {
                        'sample_id': p['sample_id'],
                        'total_lines': p['total_lines'],
                        'total_words': p['total_words'],
                        'ocr_sec': p['ocr_sec'],
                        'enhanced_cer': p['metrics_enhanced']['normalized']['cer'],
                        'enhanced_wer': p['metrics_enhanced']['normalized']['wer'],
                    }
                    for p in prod_res['pages']
                ],
            },
            {
                'experiment_id': 'reference_m1_base_epoch21',
                'checkpoint_path': base_res['checkpoint_path'],
                'checkpoint_sha256': base_res['checkpoint_sha256'],
                'vocab_sha256': base_res['vocab_sha256'],
                'model_load_sec': base_res['model_load_sec'],
                'overall_real_world': base_res['overall_real_world'],
                'overall_val_crops': base_res['overall_val_crops'],
                'per_page': [
                    {
                        'sample_id': p['sample_id'],
                        'total_lines': p['total_lines'],
                        'total_words': p['total_words'],
                        'ocr_sec': p['ocr_sec'],
                        'enhanced_cer': p['metrics_enhanced']['normalized']['cer'],
                        'enhanced_wer': p['metrics_enhanced']['normalized']['wer'],
                    }
                    for p in base_res['pages']
                ],
            },
        ],
        'new_finetune_experiments': {
            'status': 'BLOCKED_ON_ANDROID',
            'reasons': [
                'Primary training dataset (datasets/raw/tamil_word_dataset.zip, 75,736 train words) is absent on Android device; only 10 validation word crops exist locally outside the 4 held-out pages.',
                'PyTorch 2.15.0 Termux runtime lacks sympy required by torch.optim.Adam/SGD (ModuleNotFoundError: No module named sympy).',
            ],
        },
    }
    with open(os.path.join(rep_dir, 'experiment_comparison.json'), 'w', encoding='utf-8') as f:
        json.dump(comp, f, ensure_ascii=False, indent=2)
    with open(os.path.join(rep_dir, 'real_world_regression.json'), 'w', encoding='utf-8') as f:
        json.dump(comp, f, ensure_ascii=False, indent=2)

    comp_md = [
        "# M1 Checkpoint Comparison & Real-World Regression",
        "",
        "| Checkpoint | Role | Overall 4-Page CER | Overall 4-Page WER | No-Punct CER | 10-Val-Crops Exact | 10-Val-Crops CER |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for m in comp['models_compared']:
        rw = m['overall_real_world']
        vc = m['overall_val_crops']
        comp_md.append(
            f"| `{os.path.basename(m['checkpoint_path'])}` | `{m['experiment_id']}` | "
            f"{rw['enhanced_norm_cer']*100:.2f}% | {rw['enhanced_norm_wer']*100:.2f}% | "
            f"{rw['punct_insensitive_cer']*100:.2f}% | {vc['exact_match']}/{vc['num_samples']} | {vc['cer']*100:.2f}% |"
        )
    comp_md.extend([
        "",
        "## Per-Page Comparison (Production Epoch 6 vs Base Epoch 21)",
        "",
        "| Sample | Prod M1 CER | Base M1 CER | Prod M1 WER | Base M1 WER | Prod Time (s) | Base Time (s) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for pp, bp in zip(comp['models_compared'][0]['per_page'], comp['models_compared'][1]['per_page']):
        comp_md.append(
            f"| Sample {pp['sample_id']} | {pp['enhanced_cer']*100:.2f}% | {bp['enhanced_cer']*100:.2f}% | "
            f"{pp['enhanced_wer']*100:.2f}% | {bp['enhanced_wer']*100:.2f}% | {pp['ocr_sec']:.2f} | {bp['ocr_sec']:.2f} |"
        )
    comp_md.extend([
        "",
        "## New Fine-Tuning Experiments Status",
        "- **Status:** `BLOCKED_ON_ANDROID` (no new checkpoint trained).",
        "- **Blocker 1:** Insufficient local non-held-out training data (0 train samples; 10 val crops only).",
        "- **Blocker 2:** Termux PyTorch `2.15.0` raises `ModuleNotFoundError: No module named 'sympy'` on `torch.optim.Adam`/`SGD`.",
    ])
    for fname in ('experiment_comparison.md', 'real_world_regression.md'):
        with open(os.path.join(rep_dir, fname), 'w', encoding='utf-8') as f:
            f.write('\n'.join(comp_md))


def main() -> int:
    vocab_path = os.path.join(ROOT_DIR, 'reports', 'tamil_ctc_char_vocab.json')
    prod_ckpt = os.path.join(ROOT_DIR, 'checkpoints', 'crnn', 'best_model_finetuned_inference_only.pt')
    base_ckpt = os.path.join(ROOT_DIR, 'checkpoints', 'crnn', 'best_model.pt')

    prod_res = evaluate_model_suite('M1-Prod-Epoch6', prod_ckpt, vocab_path)
    base_res = evaluate_model_suite('M1-Base-Epoch21', base_ckpt, vocab_path)
    write_reports(prod_res, base_res)
    print(f"PROD 4-page CER={prod_res['overall_real_world']['enhanced_norm_cer']*100:.2f}% WER={prod_res['overall_real_world']['enhanced_norm_wer']*100:.2f}%")
    print(f"BASE 4-page CER={base_res['overall_real_world']['enhanced_norm_cer']*100:.2f}% WER={base_res['overall_real_world']['enhanced_norm_wer']*100:.2f}%")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
