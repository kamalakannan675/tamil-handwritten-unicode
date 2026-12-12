"""
punctuation.py - Two-stage Tamil handwritten punctuation recognition and optional contextual restoration.

Architecture (strictly separated stages):
1. Stage A (Visual Handwritten Punctuation Recognition):
   The locked 73-class TamilCRNN M1 vocabulary includes hyphen ('-') and Tamil
   characters/numerals, but lacks '.', ',', '?', '!', ':', ';', '"', "'".
   `analyze_word_crop_punctuation()` inspects the cleaned binary mask of each
   segmented word strip for isolated leading/trailing/standalone punctuation
   connected components using strict geometric guards so Tamil pulli dots and
   vowel kombu marks are never misclassified or stripped.
2. Stage B (Optional Intelligent Contextual Restoration):
   `restore_tamil_punctuation()` operates strictly on recognized Tamil Unicode text
   (without modifying OCR word characters or duplicating existing marks) to restore
   high-confidence missing sentence-ending full stops, question marks, or commas
   using Tamil finite-predicate and discourse-boundary rules.
3. Stage C (Version Preservation):
   Both `original_text` (Stage A visual detections only) and `enhanced_text`
   (Stage A + Stage B restoration) are retained side by side.
"""

import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from src.ocr.page_segmentation import _label_components


_PUNCT_TERMINAL_RE = re.compile(r'[.,?!:;…"\'\)\]\-]+$')
_LEADING_QUOTE_CHARS = ('"', "'", '“', '‘', '(')
_TRAILING_QUOTE_CHARS = ('"', "'", '”', '’', ')')

_FINITE_SENTENCE_END_SUFFIXES = (
    'தான்', 'தாள்', 'தார்', 'தது', 'தன',
    'த்தான்', 'த்தாள்', 'த்தார்', 'த்தது', 'த்தன',
    'ந்தான்', 'ந்தாள்', 'ந்தார்', 'ந்தது', 'ந்தன',
    'ப்பான்', 'ப்பாள்', 'ப்பார்',
    'வான்', 'வாள்', 'வார்',
    'கிறான்', 'கிறாள்', 'கிறார்', 'கிறேன்', 'கிறோம்', 'கிறாய்', 'கின்றன',
    'னான்', 'னாள்', 'னார்', 'னது', 'னன',
    'பதாகும்', 'ஆகும்', 'வில்லை', 'உண்டு', 'வேண்டும்', 'முடியும்', 'கூடும்', 'இல்லை',
    'மாறியது', 'இருந்தது', 'பெய்தது', 'தொடங்கினான்', 'அடைந்தான்', 'உணர்ந்தான்',
    'வடைந்தான்', 'தொடாங்கிளன்', 'தடங்கினான்',
)

_NEW_SENTENCE_STARTERS = {
    'அவன்', 'அவள்', 'அவர்', 'அவர்கள்', 'அது', 'அந்த', 'அந்தக்', 'அந்தப்', 'அந்தத்', 'அந்தச்',
    'இந்த', 'இந்தக்', 'இந்தப்', 'இந்தத்', 'இந்தச்',
    'ஒரு', 'சில', 'பல', 'பின்னர்', 'ஆனால்', 'அன்றிலிருந்து',
    'மழையால்', 'எனவே', 'ஆகையால்', 'இருப்பினும்', 'இதனால்',
}

_INTERROGATIVE_END_WORDS = {
    'என்ன', 'ஏன்', 'எங்கே', 'எப்போது', 'எப்படி', 'யார்', 'எத்தனை', 'எதற்கு', 'எது',
}

_INTERROGATIVE_VERB_SUFFIXES = (
    'ஆயா', 'தாயா', 'டையா', 'ல்லையா', 'உண்டா', 'தானா',
    'வந்ததா', 'செய்ததா', 'முடியுமா', 'கூடுமா', 'வேண்டுமா', 'இருக்குமா',
)

_CLAUSE_INTRODUCERS = ('கூறுவது', 'ஆகையால்', 'எனவே', 'இருப்பினும்')


def _extract_components(binary_mask: np.ndarray, min_area: int = 3) -> List[Dict[str, int]]:
    """Extract sorted bounding boxes and areas for 8-connected foreground components."""
    labeled, num_features = _label_components(binary_mask)
    if num_features == 0:
        return []
    comps: List[Dict[str, int]] = []
    for idx in range(1, num_features + 1):
        ys, xs = np.where(labeled == idx)
        area = int(len(ys))
        if area < min_area:
            continue
        x1, x2 = int(xs.min()), int(xs.max()) + 1
        y1, y2 = int(ys.min()), int(ys.max()) + 1
        comps.append({
            'x1': x1,
            'x2': x2,
            'y1': y1,
            'y2': y2,
            'w': x2 - x1,
            'h': y2 - y1,
            'area': area,
            'cx': int(round((x1 + x2 - 1) * 0.5)),
            'cy': int(round((y1 + y2 - 1) * 0.5)),
        })
    comps.sort(key=lambda c: (c['x1'], c['y1']))
    return comps


def analyze_word_crop_punctuation(
    word_binary: np.ndarray,
    line_h: int,
) -> Dict[str, Any]:
    """
    Inspect a cropped word binary mask for unambiguous handwritten punctuation marks
    located as standalone strokes or cleanly isolated leading/trailing glyphs.

    Returns dict with:
        - 'leading_punct': str
        - 'trailing_punct': str
        - 'standalone_punct': Optional[str]
        - 'stem_x1': int (relative x start for OCR crop)
        - 'stem_x2': int (relative x end for OCR crop)
        - 'detected_marks': list of dicts
    """
    if word_binary is None or word_binary.size == 0:
        return {
            'leading_punct': '',
            'trailing_punct': '',
            'standalone_punct': None,
            'stem_x1': 0,
            'stem_x2': 0,
            'detected_marks': [],
        }

    h, w = word_binary.shape
    ref_h = float(max(line_h, h, 16))
    min_cc_area = max(3, int(round(ref_h * 0.04)))
    comps = _extract_components(word_binary, min_area=min_cc_area)

    if not comps:
        return {
            'leading_punct': '',
            'trailing_punct': '',
            'standalone_punct': None,
            'stem_x1': 0,
            'stem_x2': w,
            'detected_marks': [],
        }

    # 1. Check standalone punctuation token (entire segment is punctuation)
    total_x1 = min(c['x1'] for c in comps)
    total_x2 = max(c['x2'] for c in comps)
    total_y1 = min(c['y1'] for c in comps)
    total_y2 = max(c['y2'] for c in comps)
    total_w = total_x2 - total_x1
    total_h = total_y2 - total_y1
    mid_y_rel = ((total_y1 + total_y2) * 0.5) / max(1.0, float(h))

    if (
        total_w <= max(40, int(0.65 * ref_h))
        and total_h <= max(10, int(0.18 * ref_h))
        and total_w >= 1.8 * max(1, total_h)
        and 0.25 <= mid_y_rel <= 0.78
    ):
        return {
            'leading_punct': '',
            'trailing_punct': '',
            'standalone_punct': '-',
            'stem_x1': 0,
            'stem_x2': 0,
            'detected_marks': [{'mark': '-', 'position': 'standalone', 'type': 'HYPHEN'}],
        }

    # Precompute vertical ink density in upper vs lower zone per x-column
    split_y = max(1, int(round(0.45 * h)))
    upper_cols = np.sum(word_binary[:split_y, :], axis=0)
    lower_cols = np.sum(word_binary[split_y:, :], axis=0)

    # Active-ink vertical bounds prevent excessive top/bottom padding from shifting the baseline
    act_rows = np.where(np.sum(word_binary > 0, axis=1) > 0)[0]
    act_top = int(act_rows[0]) if len(act_rows) > 0 else 0
    act_bot = int(act_rows[-1]) + 1 if len(act_rows) > 0 else h
    split_act_y = act_top + max(1, int(round(0.45 * max(1, act_bot - act_top))))
    upper_act_cols = np.sum(word_binary[act_top:split_act_y, :], axis=0)

    stem_x1 = 0
    stem_x2 = w
    leading_punct = ''
    trailing_punct = ''
    detected_marks: List[Dict[str, Any]] = []

    min_stem_w = max(14, int(round(0.28 * ref_h)))

    # 2. Check leading upper-zone double quotation mark (strictly 2 small paired upper strokes inside core line height)
    lead_candidates = []
    core_top_min = max(2, int(round(0.06 * h)))
    for c in comps:
        if (
            c['y1'] >= core_top_min
            and c['y2'] <= int(round(0.48 * h))
            and c['w'] <= max(10, int(round(0.15 * ref_h)))
            and c['h'] >= 4
            and c['h'] <= max(16, int(round(0.24 * ref_h)))
            and int(np.sum(lower_cols[c['x1']:c['x2']])) == 0
        ):
            lead_candidates.append(c)
        else:
            break

    if len(lead_candidates) >= 2:
        q_pair = lead_candidates[:2]
        lead_end = max(c['x2'] for c in q_pair)
        rest_comps = [c for c in comps if c['x1'] >= lead_end]
        if rest_comps:
            next_x1 = min(c['x1'] for c in rest_comps)
            pair_gap = q_pair[1]['x1'] - q_pair[0]['x2']
            same_y = abs(q_pair[0]['cy'] - q_pair[1]['cy']) <= max(8, int(round(0.12 * ref_h)))
            if (
                same_y
                and 0 <= pair_gap <= max(10, int(round(0.16 * ref_h)))
                and (next_x1 - lead_end) >= max(3, int(round(0.04 * ref_h)))
                and (total_x2 - next_x1) >= max(24, int(round(0.45 * ref_h)))
            ):
                leading_punct = '"'
                stem_x1 = max(0, next_x1 - max(2, int(round(0.04 * ref_h))))
                detected_marks.append({'mark': '"', 'position': 'leading', 'type': 'QUOTE'})

    # 3. Check trailing right-edge punctuation marks cleanly isolated from preceding stem
    remaining_comps = [c for c in comps if c['x1'] >= stem_x1]
    max_punct_dot_w = max(12, int(round(0.18 * ref_h)))
    max_punct_dot_h = max(14, int(round(0.22 * ref_h)))
    min_gap = max(2, int(round(0.025 * ref_h)))

    def _preceding_body_end(target_x1: int) -> int:
        left_boxes = [c for c in remaining_comps if c['x2'] <= target_x1]
        if not left_boxes:
            return stem_x1
        return max(c['x2'] for c in left_boxes)

    # 3a. Trailing Colon ':' (two vertically stacked compact dots at right edge)
    right_small = [
        c for c in remaining_comps
        if c['x1'] >= max(stem_x1 + min_stem_w, total_x2 - max(22, int(round(0.35 * ref_h))))
        and c['w'] <= max(12, int(round(0.20 * ref_h)))
        and c['h'] <= max(16, int(round(0.24 * ref_h)))
    ]
    colon_edge_dots = [
        c for c in right_small
        if c['x2'] >= total_x2 - max(10, int(round(0.16 * ref_h)))
    ]
    if len(colon_edge_dots) == 2:
        c_top, c_bot = sorted(colon_edge_dots, key=lambda c: c['cy'])
        x_overlap_or_close = abs(c_top['cx'] - c_bot['cx']) <= max(6, int(round(0.14 * ref_h)))
        y_gap = c_bot['y1'] - c_top['y2']
        col_x1 = min(c_top['x1'], c_bot['x1'])
        col_x2 = max(c_top['x2'], c_bot['x2'])
        other_in_cols = [
            c for c in remaining_comps
            if c not in colon_edge_dots and c['x2'] > col_x1 and c['x1'] < col_x2
        ]
        prev_x2 = _preceding_body_end(col_x1)
        if (
            not other_in_cols
            and x_overlap_or_close
            and y_gap >= 1
            and 0.18 * h <= c_top['cy'] <= 0.68 * h
            and 0.42 * h <= c_bot['cy'] <= 0.94 * h
            and (col_x1 - prev_x2) >= min_gap
            and (prev_x2 - stem_x1) >= min_stem_w
        ):
            trailing_punct = ':'
            stem_x2 = min(w, prev_x2 + max(2, int(round(0.04 * ref_h))))
            detected_marks.append({'mark': ':', 'position': 'trailing', 'type': 'COLON'})

    # 3b. Trailing Ellipsis '...' (2..N horizontally aligned tiny baseline dots)
    if not trailing_punct and len(right_small) >= 1:
        cand_dots = sorted(
            [
                c for c in remaining_comps
                if c['w'] <= max_punct_dot_w
                and c['h'] <= max_punct_dot_h
                and (c['cy'] / max(1.0, float(h))) >= 0.54
                and int(np.sum(upper_cols[c['x1']:c['x2']])) == 0
            ],
            key=lambda c: c['x1'],
        )
        cluster: List[Dict[str, int]] = []
        for c in reversed(cand_dots):
            if not cluster:
                if (total_x2 - c['x2']) <= max(10, int(round(0.16 * ref_h))):
                    cluster.append(c)
            else:
                prev_c = cluster[-1]
                if (prev_c['x1'] - c['x2']) <= max(16, int(round(0.28 * ref_h))):
                    cluster.append(c)
                else:
                    break
        # Peel leftmost dot(s) if the first dot overlaps or touches the preceding consonant overhang,
        # while retaining at least 2 cleanly isolated baseline dots at the trailing edge.
        while len(cluster) >= 2:
            cl_x1 = min(c['x1'] for c in cluster)
            prev_x2 = _preceding_body_end(cl_x1)
            no_tall_above = not any(
                c for c in remaining_comps if c not in cluster and c['x2'] > cl_x1
            )
            if no_tall_above and (cl_x1 - prev_x2) >= min_gap and (prev_x2 - stem_x1) >= min_stem_w:
                trailing_punct = '...'
                stem_x2 = min(w, prev_x2 + max(2, int(round(0.04 * ref_h))))
                detected_marks.append({'mark': '...', 'position': 'trailing', 'type': 'ELLIPSIS'})
                break
            cluster.pop()

    # 3c. Trailing closing double quote '"' (requires 2 paired upper strokes, never trims single dots/hooks)
    if not trailing_punct:
        tail_upper = sorted(
            [
                c for c in remaining_comps
                if c['x1'] >= stem_x1 + max(min_stem_w, int(round(0.40 * ref_h)))
                and c['y1'] >= core_top_min
                and c['y2'] <= int(round(0.48 * h))
                and c['w'] <= max(10, int(round(0.14 * ref_h)))
                and c['h'] >= 4
                and c['h'] <= max(16, int(round(0.24 * ref_h)))
                and int(np.sum(lower_cols[c['x1']:c['x2']])) == 0
            ],
            key=lambda c: c['x1'],
        )
        if len(tail_upper) >= 2:
            q_pair = tail_upper[-2:]
            qx1 = q_pair[0]['x1']
            qx2 = q_pair[1]['x2']
            pair_gap = q_pair[1]['x1'] - q_pair[0]['x2']
            same_y = abs(q_pair[0]['cy'] - q_pair[1]['cy']) <= max(8, int(round(0.12 * ref_h)))
            prev_x2 = _preceding_body_end(qx1)
            no_overlap = not any(c for c in remaining_comps if c not in q_pair and c['x2'] > qx1)
            if (
                no_overlap
                and same_y
                and (total_x2 - qx2) <= max(10, int(round(0.16 * ref_h)))
                and 0 <= pair_gap <= max(10, int(round(0.16 * ref_h)))
                and (qx1 - prev_x2) >= max(3, int(round(0.04 * ref_h)))
                and (prev_x2 - stem_x1) >= max(24, int(round(0.45 * ref_h)))
            ):
                trailing_punct = '"'
                stem_x2 = min(w, prev_x2 + max(2, int(round(0.04 * ref_h))))
                detected_marks.append({'mark': '"', 'position': 'trailing', 'type': 'QUOTE'})

    if not trailing_punct and remaining_comps:
        # Check single trailing baseline dot '.' or comma ',' isolated horizontally from preceding stem
        rc = max(remaining_comps, key=lambda c: (c['x2'], c['x1']))
        if rc['x2'] >= total_x2 - max(6, int(round(0.08 * ref_h))):
            rc_x1 = rc['x1']
            prev_x2 = _preceding_body_end(rc_x1)
            no_other_in_cols = not any(
                c for c in remaining_comps if c is not rc and c['x2'] > rc_x1 and c['x1'] < rc['x2']
            )
            top_clear_pad = int(np.sum(upper_cols[rc['x1']:rc['x2']])) == 0
            top_clear_act = int(np.sum(upper_act_cols[rc['x1']:rc['x2']])) == 0
            rel_cy_pad = rc['cy'] / max(1.0, float(h))
            comma_act_ok = top_clear_act and rc['y1'] >= max(1, int(round(0.55 * act_bot)))
            period_act_ok = top_clear_act and rc['y1'] >= max(1, int(round(0.52 * act_bot)))
            pad_ok = top_clear_pad and rel_cy_pad >= 0.55
            if (
                no_other_in_cols
                and (pad_ok or period_act_ok)
                and (rc_x1 - prev_x2) >= min_gap
                and (prev_x2 - stem_x1) >= min_stem_w
                and rc['w'] <= max(14, int(round(0.22 * ref_h)))
            ):
                if (
                    (pad_ok or comma_act_ok)
                    and rc['h'] >= max(7, int(round(0.13 * ref_h)))
                    and rc['h'] >= 1.45 * rc['w']
                    and rc['h'] <= int(round(0.36 * ref_h))
                ):
                    trailing_punct = ','
                    mtype = 'COMMA'
                elif (
                    rc['w'] >= 3
                    and rc['h'] >= 3
                    and rc['area'] >= 6
                    and rc['h'] <= max(12, int(round(0.18 * ref_h)))
                    and rc['w'] <= max(12, int(round(0.18 * ref_h)))
                ):
                    trailing_punct = '.'
                    mtype = 'FULL_STOP'
                else:
                    mtype = None
                if mtype:
                    stem_x2 = min(w, prev_x2 + max(2, int(round(0.04 * ref_h))))
                    detected_marks.append({'mark': trailing_punct, 'position': 'trailing', 'type': mtype})

    return {
        'leading_punct': leading_punct,
        'trailing_punct': trailing_punct,
        'standalone_punct': None,
        'stem_x1': int(stem_x1),
        'stem_x2': int(stem_x2),
        'detected_marks': detected_marks,
    }


def _strip_quotes(token: str) -> str:
    return token.strip(''.join(_LEADING_QUOTE_CHARS + _TRAILING_QUOTE_CHARS))


def _has_terminal_punct(token: str) -> bool:
    core = token.rstrip(''.join(_TRAILING_QUOTE_CHARS))
    return bool(core and _PUNCT_TERMINAL_RE.search(core))


def restore_tamil_punctuation(
    original_text: str,
    structured_lines: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Stage B: Optionally restore high-confidence missing sentence punctuation
    (full stops, commas before quote introducers, and clear Tamil questions)
    using contextual Tamil grammatical rules WITHOUT duplicating existing marks
    or inserting punctuation inside words.

    Always preserves `original_text` separately from `enhanced_text`.
    """
    if not original_text or not original_text.strip():
        return {
            'original_text': original_text or '',
            'enhanced_text': original_text or '',
            'restored_count': 0,
            'restored_marks': [],
        }

    paragraphs = original_text.split('\n\n')
    enhanced_paragraphs: List[str] = []
    restored_marks: List[Dict[str, Any]] = []

    for p_idx, para in enumerate(paragraphs):
        raw_lines = para.split('\n')
        non_empty_lines = [l for l in raw_lines if l.strip()]
        if not non_empty_lines:
            enhanced_paragraphs.append(para)
            continue

        para_tokens_flat = ' '.join(non_empty_lines).split()
        # Preserve document title headings (first paragraph) and signature lines (e.g. "- கமலகண்ணன்")
        is_short_heading_or_sig = (
            len(non_empty_lines) == 1
            and (para_tokens_flat[0] == '-' or (p_idx == 0 and len(para_tokens_flat) <= 4))
        )
        if is_short_heading_or_sig:
            enhanced_paragraphs.append(para)
            continue

        # Process line-by-line tokens while looking ahead across line boundaries within the same paragraph
        line_token_lists = [l.split() for l in raw_lines]
        flat_positions: List[Tuple[int, int]] = [
            (li, wi)
            for li, toks in enumerate(line_token_lists)
            for wi in range(len(toks))
        ]

        for idx, (li, wi) in enumerate(flat_positions):
            tok = line_token_lists[li][wi]
            if not tok or _has_terminal_punct(tok):
                continue

            core = _strip_quotes(tok)
            if not core:
                continue

            next_tok = None
            if idx + 1 < len(flat_positions):
                nli, nwi = flat_positions[idx + 1]
                next_tok = line_token_lists[nli][nwi]
            is_para_end = (idx == len(flat_positions) - 1)

            next_core = _strip_quotes(next_tok) if next_tok else ''
            at_boundary = is_para_end or (next_core in _NEW_SENTENCE_STARTERS)

            restored_char = None
            rule_name = None

            if at_boundary and (
                core in _INTERROGATIVE_END_WORDS
                or any(core.endswith(suf) for suf in _INTERROGATIVE_VERB_SUFFIXES)
            ):
                restored_char = '?'
                rule_name = 'TAMIL_INTERROGATIVE'
            elif (
                next_tok
                and core in _CLAUSE_INTRODUCERS
                and next_tok[0] in ('"', '“')
            ):
                restored_char = ','
                rule_name = 'QUOTE_INTRODUCER_COMMA'
            elif at_boundary and any(core.endswith(suf) for suf in _FINITE_SENTENCE_END_SUFFIXES):
                restored_char = '.'
                rule_name = 'TAMIL_FINITE_SENTENCE_END'

            if restored_char:
                if tok[-1] in _TRAILING_QUOTE_CHARS:
                    updated = tok[:-1] + restored_char + tok[-1]
                else:
                    updated = tok + restored_char
                line_token_lists[li][wi] = updated
                restored_marks.append({
                    'paragraph_idx': p_idx,
                    'line_idx_in_para': li,
                    'word': core,
                    'mark': restored_char,
                    'rule': rule_name,
                })

        rebuilt_lines = [' '.join(toks) if toks else '' for toks in line_token_lists]
        enhanced_paragraphs.append(unicodedata.normalize('NFC', '\n'.join(rebuilt_lines)))

    enhanced_text = unicodedata.normalize('NFC', '\n\n'.join(enhanced_paragraphs))
    return {
        'original_text': original_text,
        'enhanced_text': enhanced_text,
        'restored_count': len(restored_marks),
        'restored_marks': restored_marks,
    }
