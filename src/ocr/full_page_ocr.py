"""
full_page_ocr.py - End-to-End Tamil Handwritten Full-Page OCR Engine.

Orchestrates:
1. Document loading (from file path, byte stream, or PIL Image).
2. Zero-dependency Page & Word Segmentation (PageSegmenter).
3. Preprocessing word crops to aspect-ratio scaled grayscale tensors (H=64, W proportional),
   with adaptive background illumination normalization matching the IIIT-INDIC-HW training distribution.
4. CRNN + CTC batch inference.
5. Tamil Grapheme-Aware Unicode reconstruction:
   - Preserves Tamil base characters and combining marks (pulli, vowel signs).
   - Prevents artificial intra-word spaces.
   - Enforces Unicode NFC normalization.
6. Clean line and paragraph assembly preserving natural reading order.
7. Optional developer diagnostics (`debug=True`).
"""

import os
import unicodedata
from typing import List, Dict, Any, Union, Tuple, Optional
import numpy as np
from PIL import Image, ImageOps
import torch

from src.data.vocab import TamilCTCCharacterVocabulary, TAMIL_COMBINING_MARKS, repair_geminate_virama
from src.models.crnn import TamilCRNN
from src.inference.ctc_decoder import ctc_greedy_decode, compute_ctc_word_confidence
from src.ocr.page_segmentation import PageSegmenter, otsu_threshold
from src.ocr.punctuation import analyze_word_crop_punctuation, restore_tamil_punctuation

# Tamil Unicode Codepoint Sets for Non-Destructive Advisory Validation
TAMIL_INDEPENDENT_VOWELS = set(range(0x0B85, 0x0B95))  # அ to ஔ
TAMIL_CONSONANTS = set(range(0x0B95, 0x0BA0)) | set(range(0x0BA3, 0x0BA5)) | set(range(0x0BA8, 0x0BAF)) | set(range(0x0BB0, 0x0BBA))
TAMIL_VOWEL_SIGNS = set(range(0x0BBE, 0x0BCD)) | {0x0BD7}  # ா to ௌ, plus length mark ௗ
TAMIL_VIRAMA = 0x0BCD  # ்

# Whitelist of legitimate single-syllable / short independent Tamil words
# Used as a safeguard to ensure valid separate words (e.g. 'நீ தான்') are NEVER fused.
INDEPENDENT_SHORT_WORDS = {
    'நீ', 'தீ', 'வா', 'போ', 'கை', 'பூ', 'தை', 'மை', 'நா', 'தா',
    'என்', 'உன்', 'தன்', 'முன்', 'பின்', 'நாள்', 'பால்', 'தான்', 'ஆம்', 'ஒரு', 'அது', 'ஓடி'
}

def _resolve_bool_env_flag(env_var: str, explicit_setting: Optional[bool] = None) -> bool:
    """Resolve an opt-in boolean feature flag from explicit argument or environment variable."""
    if explicit_setting is not None:
        return bool(explicit_setting)
    val = os.environ.get(env_var, '').strip().lower()
    return val in {'true', '1', 'yes'}


def is_word_refusion_enabled(explicit_setting: Optional[bool] = None) -> bool:
    """
    Resolves the feature flag for word re-fusion:
    - If explicit_setting is provided (not None), returns its boolean value.
    - Otherwise, checks environment variable ENABLE_WORD_REFUSION.
    - Default is strictly False: only affirmative values ('true', '1', 'yes') enable the feature.
    - Missing, empty, or unrecognized values safely resolve to False.
    """
    return _resolve_bool_env_flag('ENABLE_WORD_REFUSION', explicit_setting)


def is_enhanced_segmentation_enabled(explicit_setting: Optional[bool] = None) -> bool:
    """Resolves the opt-in feature flag for Phase 2 enhanced page segmentation (default: False)."""
    return _resolve_bool_env_flag('ENABLE_ENHANCED_SEGMENTATION', explicit_setting)


def is_enhanced_preprocessing_enabled(explicit_setting: Optional[bool] = None) -> bool:
    """Resolves the opt-in feature flag for gated Otsu-white + LANCZOS preprocessing (default: False)."""
    return _resolve_bool_env_flag('ENABLE_ENHANCED_PREPROCESSING', explicit_setting)

def validate_tamil_unicode_sequence(text: str) -> List[Dict[str, Any]]:
    """
    Validates Tamil Unicode text and returns a list of structural/orthographic anomalies
    WITHOUT modifying or deleting characters (non-destructive advisory validator).
    
    Checks:
    1. LEADING_COMBINING_MARK: Combining mark or virama appearing without a preceding base character.
    2. INVALID_VOWEL_COMBINATION: Independent vowel (அ-ஔ) followed by combining mark or virama (e.g. 'உி').
    3. CONSECUTIVE_VIRAMA: Multiple consecutive virama marks (e.g. 'க்்').
    4. MULTIPLE_VOWEL_SIGNS: Multiple consecutive dependent vowel signs on a base character.
    """
    if not text:
        return []
        
    text_nfc = unicodedata.normalize('NFC', text)
    anomalies = []
    
    # Check 1: Leading combining mark at token starts
    tokens = text_nfc.split()
    token_offset = 0
    for token in tokens:
        idx = text_nfc.find(token, token_offset)
        if idx >= 0:
            token_offset = idx + len(token)
            if ord(token[0]) in (TAMIL_VOWEL_SIGNS | {TAMIL_VIRAMA}):
                anomalies.append({
                    'type': 'LEADING_COMBINING_MARK',
                    'pos': idx,
                    'sequence': token[0],
                    'codepoints': f"U+{ord(token[0]):04X}",
                    'description': f"Token begins with an orphaned combining mark '{token[0]}' without a base character"
                })
                
    # Check 2: Independent vowel immediately followed by combining mark or virama
    for i in range(len(text_nfc) - 1):
        c1, c2 = ord(text_nfc[i]), ord(text_nfc[i + 1])
        if c1 in TAMIL_INDEPENDENT_VOWELS and (c2 in TAMIL_VOWEL_SIGNS or c2 == TAMIL_VIRAMA):
            anomalies.append({
                'type': 'INVALID_VOWEL_COMBINATION',
                'pos': i,
                'sequence': text_nfc[i:i + 2],
                'codepoints': f"U+{c1:04X} + U+{c2:04X}",
                'description': f"Independent vowel '{chr(c1)}' is illegally followed by combining mark '{chr(c2)}'"
            })
            
    # Check 3: Consecutive viramas
    for i in range(len(text_nfc) - 1):
        c1, c2 = ord(text_nfc[i]), ord(text_nfc[i + 1])
        if c1 == TAMIL_VIRAMA and c2 == TAMIL_VIRAMA:
            anomalies.append({
                'type': 'CONSECUTIVE_VIRAMA',
                'pos': i,
                'sequence': text_nfc[i:i + 2],
                'codepoints': f"U+{c1:04X} + U+{c2:04X}",
                'description': 'Consecutive virama (pulli) marks detected'
            })
            
    # Check 4: Multiple consecutive vowel signs
    for i in range(len(text_nfc) - 1):
        c1, c2 = ord(text_nfc[i]), ord(text_nfc[i + 1])
        if c1 in TAMIL_VOWEL_SIGNS and c2 in TAMIL_VOWEL_SIGNS:
            anomalies.append({
                'type': 'MULTIPLE_VOWEL_SIGNS',
                'pos': i,
                'sequence': text_nfc[i:i + 2],
                'codepoints': f"U+{c1:04X} + U+{c2:04X}",
                'description': f"Consecutive dependent vowel signs '{chr(c1)}{chr(c2)}' detected"
            })
            
    return anomalies


def guard_consecutive_virama_with_logits(
    text: str,
    logits: torch.Tensor,
    vocab: TamilCTCCharacterVocabulary,
    blank_idx: int = 0,
    max_uncertain_prob: float = 0.85,
    max_uncertain_margin: float = 0.50,
) -> Tuple[str, bool]:
    """
    Evidence-gated P0 post-CTC guard for strictly illegal consecutive virama marks ('\\u0bcd\\u0bcd').

    Consecutive virama marks cannot occur in valid Tamil orthography and trigger OpenType dotted
    circles (U+25CC). When '\\u0bcd\\u0bcd' appears in greedy CTC output, checks per-character
    softmax confidence and suppresses duplicate viramas only when backed by low CTC emission
    evidence (peak softmax < max_uncertain_prob or margin < max_uncertain_margin).
    """
    if not text or '\u0bcd\u0bcd' not in text or logits is None or logits.numel() == 0:
        return text, False

    if logits.dim() == 3:
        seq_logits = logits[:, 0, :] if logits.size(1) == 1 else logits[0, :, :]
    elif logits.dim() == 2:
        seq_logits = logits
    else:
        return text, False

    probs = torch.softmax(seq_logits.float(), dim=-1)
    k = min(2, probs.size(-1))
    top_p, top_i = torch.topk(probs, k=k, dim=-1)

    char_entries: List[Tuple[str, float, float]] = []
    prev_tok = None
    run_tok = None
    run_probs: List[float] = []
    run_margins: List[float] = []

    def _flush_run():
        if run_tok is None or run_tok == blank_idx or not run_probs:
            return
        tok_str = vocab.idx2char.get(run_tok, '')
        peak_p = max(run_probs)
        peak_m = max(run_margins)
        for ch in tok_str:
            char_entries.append((ch, peak_p, peak_m))

    for t in range(seq_logits.size(0)):
        tok = int(top_i[t, 0].item())
        p1 = float(top_p[t, 0].item())
        p2 = float(top_p[t, 1].item()) if k > 1 else 0.0
        margin = p1 - p2
        if tok != prev_tok:
            _flush_run()
            prev_tok = tok
            run_tok = tok
            run_probs, run_margins = [], []
        if tok != blank_idx:
            run_probs.append(p1)
            run_margins.append(margin)
    _flush_run()

    # Align character stream conservatively when trimmed/normalized strings match collapsed stream
    collapsed_str = unicodedata.normalize('NFC', ''.join(c for c, _, _ in char_entries)).strip()
    if collapsed_str != unicodedata.normalize('NFC', text).strip():
        return text, False

    out_chars: List[str] = []
    suppressed = False
    for ch, peak_p, peak_m in char_entries:
        if (
            ch == '\u0bcd'
            and out_chars
            and out_chars[-1] == '\u0bcd'
            and (peak_p < max_uncertain_prob or peak_m < max_uncertain_margin)
        ):
            suppressed = True
            continue
        out_chars.append(ch)

    if not suppressed:
        return text, False
    return unicodedata.normalize('NFC', ''.join(out_chars)).strip(), True


class TamilFullPageOCR:
    def __init__(self,
                 checkpoint_path: str = "checkpoints/crnn/best_model.pt",
                 vocab_path: str = "reports/tamil_ctc_char_vocab.json",
                 device: str = "auto",
                 target_height: int = 64,
                 max_width: int = 512,
                 enhanced_segmentation: Optional[bool] = None,
                 enhanced_preprocessing: Optional[bool] = None):
        """
        Initializes the Full-Page OCR pipeline.
        """
        if device == "auto":
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)
            
        self.target_height = target_height
        self.max_width = max_width
        self.enhanced_segmentation = is_enhanced_segmentation_enabled(enhanced_segmentation)
        self.enhanced_preprocessing = is_enhanced_preprocessing_enabled(enhanced_preprocessing)
        self.segmenter = PageSegmenter(enhanced_segmentation=self.enhanced_segmentation)
        
        # Load Vocabulary
        self.vocab = TamilCTCCharacterVocabulary()
        if os.path.exists(vocab_path):
            self.vocab.load_from_json(vocab_path)
        else:
            raise FileNotFoundError(f"Vocabulary file not found at {vocab_path}")
            
        self.num_classes = len(self.vocab)
        
        # Load Model Checkpoint if available
        self.model = None
        if os.path.exists(checkpoint_path):
            ckpt = torch.load(checkpoint_path, map_location=self.device, weights_only=True)
            hidden_size = ckpt.get('hidden_size', 256)
            self.model = TamilCRNN(num_classes=self.num_classes, in_channels=1, hidden_size=hidden_size).to(self.device)
            self.model.load_state_dict(ckpt['model_state_dict'])
            self.model.eval()
            print(f"[TamilFullPageOCR] Loaded weights from {checkpoint_path} onto {self.device}.")
        else:
            print(f"[TamilFullPageOCR] Warning: Checkpoint {checkpoint_path} not found. Running in mock/untrained mode.")
            self.model = TamilCRNN(num_classes=self.num_classes, in_channels=1, hidden_size=256).to(self.device)
            self.model.eval()

    def preprocess_word_crop(self, pil_crop: Image.Image) -> torch.Tensor:
        """
        Converts a PIL word crop into normalized (1, 1, 64, W) tensor where W is a multiple of 4.
        When `self.enhanced_preprocessing` is True (C4 Gated Otsu-White + LANCZOS), preserves clean
        white-paper crops (p75 >= 242 and p95 >= 250) on the BILINEAR dataset path while normalizing
        camera/notebook paper shadows and textures onto crisp LANCZOS H=64 strokes.
        """
        gray = pil_crop.convert('L')
        orig_w, orig_h = gray.size
        arr = np.array(gray, dtype=np.float32)

        if self.enhanced_preprocessing:
            is_clean_white = float(np.percentile(arr, 75)) >= 242.0 and float(np.percentile(arr, 95)) >= 250.0
            if is_clean_white:
                resample = Image.Resampling.BILINEAR
            else:
                ink_density = float(np.mean(arr < 128.0))
                p_lo_pct, p_hi_pct = (2, 98) if ink_density < 0.05 else (5, 95)
                p_low, p_high = np.percentile(arr, (p_lo_pct, p_hi_pct))
                if (p_high - p_low) > 15:
                    arr = np.clip((arr - p_low) / (p_high - p_low) * 255.0, 0, 255)
                t_otsu = otsu_threshold(arr.astype(np.uint8))
                bg_cut = min(235.0, max(float(t_otsu) + 25.0, 175.0))
                arr = np.where(arr >= bg_cut, 255.0, np.clip(arr / bg_cut * 235.0, 0, 255))
                gray = Image.fromarray(arr.astype(np.uint8))
                resample = Image.Resampling.LANCZOS
        else:
            # Candidate D baseline: ink-density-gated adaptive percentile stretching + BILINEAR
            ink_density = float(np.mean(arr < 128.0))
            p_lo_pct, p_hi_pct = (2, 98) if ink_density < 0.05 else (5, 95)
            p_low, p_high = np.percentile(arr, (p_lo_pct, p_hi_pct))
            if (p_high - p_low) > 15:
                arr = np.clip((arr - p_low) / (p_high - p_low) * 255.0, 0, 255)
            gray = Image.fromarray(arr.astype(np.uint8))
            resample = Image.Resampling.BILINEAR

        new_w = max(16, min(self.max_width, int(round(orig_w * self.target_height / max(1, orig_h)))))
        # Pad width to nearest multiple of 4 (CNN downsamples W by 4)
        if new_w % 4 != 0:
            new_w = ((new_w // 4) + 1) * 4

        resized = gray.resize((new_w, self.target_height), resample)
        img_np = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
        tensor = torch.from_numpy(img_np).unsqueeze(0).unsqueeze(0)  # (1, 1, 64, W)
        return tensor

    def recognize_word_crop_detailed(self, pil_crop: Image.Image) -> Dict[str, Any]:
        """
        Performs CRNN forward pass and CTC decoding for a single word crop, returning
        raw CTC output, geminate-repaired text, NFC canonical output, uncalibrated CTC
        softmax confidence diagnostics, and non-destructive Tamil Unicode anomaly flags.
        """
        tensor = self.preprocess_word_crop(pil_crop).to(self.device)
        with torch.inference_mode():
            logits = self.model(tensor)  # (T, 1, num_classes)
            decoded = ctc_greedy_decode(logits, self.vocab, blank_idx=0)
            conf = compute_ctc_word_confidence(logits, blank_idx=0)
            raw_word = (decoded[0] if decoded else "").strip()
            guarded_word, virama_guard_applied = guard_consecutive_virama_with_logits(
                raw_word, logits, self.vocab, blank_idx=0
            )
        del tensor, logits
        repaired_word = repair_geminate_virama(guarded_word)
        final_word = unicodedata.normalize('NFC', repaired_word)
        return {
            'raw_ctc_text': raw_word,
            'repaired_text': repaired_word,
            'text': final_word,
            'repair_applied': bool(repaired_word != raw_word),
            'virama_guard_applied': bool(virama_guard_applied),
            'confidence': conf,
            'uncertain': bool(conf['uncertain']),
            'anomalies': validate_tamil_unicode_sequence(final_word),
        }

    def recognize_word_crop(self, pil_crop: Image.Image) -> str:
        """
        Performs CRNN forward pass and CTC decoding for a single word crop.
        Returns canonical Unicode NFC string.
        """
        return self.recognize_word_crop_detailed(pil_crop)['text']

    def assess_image_quality(self, input_source: Union[str, Image.Image]) -> Dict[str, Any]:
        """
        Lightweight pre-flight image quality assessment.
        Estimates detected text line heights without running expensive neural inference.
        """
        if isinstance(input_source, str):
            with Image.open(input_source) as raw_im:
                page_img = ImageOps.exif_transpose(raw_im).convert('RGB')
        else:
            page_img = ImageOps.exif_transpose(input_source).convert('RGB')
        return self.segmenter.assess_image_quality(page_img)

    @staticmethod
    def assemble_line_words(words_list: List[str]) -> str:
        """
        Intelligently reconstructs a text line from recognized word tokens:
        1. Preserves true word boundaries with a single space.
        2. Merges orphaned combining marks (pulli ், vowel signs ா, ி, ீ, etc.)
           into the preceding word without inserting spaces.
        3. Normalizes final line to canonical Unicode NFC.
        """
        if not words_list:
            return ""
            
        assembled_parts = []
        for word in words_list:
            clean_word = repair_geminate_virama(word.strip())
            if not clean_word:
                continue
                
            # Check if this word token starts with a combining mark
            # In Tamil, combining marks cannot stand alone; attach to preceding token
            first_char = clean_word[0]
            if assembled_parts and first_char in TAMIL_COMBINING_MARKS:
                assembled_parts[-1] = assembled_parts[-1] + clean_word
            else:
                assembled_parts.append(clean_word)
                
        line_str = " ".join(assembled_parts)
        return unicodedata.normalize('NFC', line_str)

    def refuse_adjacent_word_segments(self,
                                      page_img: Image.Image,
                                      line_bbox: List[int],
                                      base_words: List[Dict[str, Any]],
                                      max_gap_ratio: float = 0.15,
                                      max_gap_px: int = 8) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Experimental prototype: Evaluates adjacent word crops separated by an intra-word
        pen lift and re-fuses them if geometric, orthographic, and acoustic evidence
        demonstrates an over-segmentation.

        Decision Rules:
        1. Geometric proximity: gap <= max_gap_px and gap / line_h <= max_gap_ratio (or gap <= 4px).
        2. Non-independence: Never fuses if both tokens are legitimate independent words in INDEPENDENT_SHORT_WORDS.
        3. Fragment trigger: Initiated if W1 is a bare consonant (e.g. 'ப'), narrow fragment, or gap <= 3px.
        4. Acoustic verification: Evaluates combined crop CRNN inference.
        5. Acceptance: Accepted only if combined prediction resolves the fragment without Unicode anomalies.
        """
        line_h = max(1, line_bbox[3])
        i = 0
        new_words = []
        fusion_events = []

        while i < len(base_words):
            if i == len(base_words) - 1:
                new_words.append(base_words[i])
                break

            w1 = base_words[i]
            w2 = base_words[i + 1]

            x1_right = w1['bbox'][0] + w1['bbox'][2]
            x2_left = w2['bbox'][0]
            gap_px = x2_left - x1_right
            gap_ratio = gap_px / line_h

            is_close = (gap_px <= max_gap_px and gap_ratio <= max_gap_ratio) or (gap_px <= 4)
            t1 = w1['text']
            t2 = w2['text']

            both_independent = (t1 in INDEPENDENT_SHORT_WORDS and t2 in INDEPENDENT_SHORT_WORDS)
            is_bare_consonant = (len(t1) == 1 and ord(t1[0]) in TAMIL_CONSONANTS)
            is_narrow = (w1['bbox'][2] < 0.45 * line_h)

            should_test_refusion = is_close and not both_independent and (is_bare_consonant or is_narrow or gap_px <= 3)

            if should_test_refusion:
                ux1 = min(w1['bbox'][0], w2['bbox'][0])
                uy1 = min(w1['bbox'][1], w2['bbox'][1])
                ux2 = max(w1['bbox'][0] + w1['bbox'][2], w2['bbox'][0] + w2['bbox'][2])
                uy2 = max(w1['bbox'][1] + w1['bbox'][3], w2['bbox'][1] + w2['bbox'][3])

                try:
                    comb_crop = page_img.crop((ux1, uy1, ux2, uy2))
                    comb_pred = self.recognize_word_crop(comb_crop)
                except Exception as e:
                    # Defensive fallback: union crop failure must never terminate entire OCR
                    fusion_events.append({
                        'pair': (t1, t2),
                        'gap_px': gap_px,
                        'gap_ratio': round(gap_ratio, 3),
                        'combined_pred': '',
                        'accepted': False,
                        'reason': f"Exception during union crop inference: {type(e).__name__}"
                    })
                    new_words.append(w1)
                    i += 1
                    continue

                has_anomaly = bool(validate_tamil_unicode_sequence(comb_pred))
                is_valid_expansion = (
                    len(comb_pred) >= max(len(t1), len(t2)) and
                    not has_anomaly and
                    comb_pred not in (t1, t2)
                )

                accept = False
                reason = ""
                if is_bare_consonant and comb_pred.startswith(t1) and not has_anomaly:
                    accept = True
                    reason = f"Bare consonant '{t1}' fused into '{comb_pred}'"
                elif is_close and is_valid_expansion and (t1 not in INDEPENDENT_SHORT_WORDS or t2 not in INDEPENDENT_SHORT_WORDS):
                    accept = True
                    reason = f"Narrow fragment '{t1}' + '{t2}' fused into '{comb_pred}'"
                else:
                    accept = False
                    reason = f"Rejected: is_valid_expansion={is_valid_expansion}, anomaly={has_anomaly}"

                fusion_events.append({
                    'pair': (t1, t2),
                    'gap_px': gap_px,
                    'gap_ratio': round(gap_ratio, 3),
                    'combined_pred': comb_pred,
                    'accepted': accept,
                    'reason': reason
                })

                if accept:
                    new_w = {
                        'word_idx': len(new_words),
                        'bbox': [ux1, uy1, ux2 - ux1, uy2 - uy1],
                        'text': comb_pred,
                        'crop': comb_crop
                    }
                    new_words.append(new_w)
                    i += 2
                    continue

            new_words.append(w1)
            i += 1

        for idx, w in enumerate(new_words):
            w['word_idx'] = idx

        return new_words, fusion_events

    def process_document(self, input_source: Union[str, Image.Image], debug: bool = False, enable_word_refusion: Optional[bool] = None) -> Dict[str, Any]:
        """
        Performs full-page layout analysis, line/word segmentation, recognition,
        and natural reading-order Unicode assembly.
        
        Args:
            input_source: File path string or PIL.Image instance.
            debug: If True, include raw tokens and per-word diagnostic details.
            
        Returns:
            Dict containing:
            - 'full_text': Formatted multiline Tamil Unicode text
            - 'total_lines': Number of segmented lines
            - 'total_words': Number of segmented words
            - 'lines': Detailed structured hierarchy with bounding boxes
            - 'image_size': [width, height]
        """
        if isinstance(input_source, str):
            with Image.open(input_source) as raw_im:
                page_img = ImageOps.exif_transpose(raw_im).convert('RGB')
        else:
            page_img = ImageOps.exif_transpose(input_source).convert('RGB')
            
        # 1. Page Layout and Line/Word Segmentation
        segmented_lines = self.segmenter.process_page(page_img)
        
        structured_lines = []
        total_words_count = 0
        all_min_confs = []
        uncertain_words_count = 0
        recognized_punctuation = []
        
        # 2. Sequential Word Recognition (+ Stage A visual punctuation detection)
        for line_pos, line in enumerate(segmented_lines):
            line_words = []
            line_raw_tokens = []
            line_h = max(1, int(line['bbox'][3]))
            
            for word_item in line['words']:
                crop = word_item['crop']
                word_bin = word_item.pop('binary_mask', None)
                punct_info = analyze_word_crop_punctuation(word_bin, line_h) if word_bin is not None else {
                    'leading_punct': '',
                    'trailing_punct': '',
                    'standalone_punct': None,
                    'stem_x1': 0,
                    'stem_x2': crop.width,
                    'detected_marks': [],
                }

                if punct_info.get('standalone_punct'):
                    standalone = punct_info['standalone_punct']
                    recognized_word = standalone
                    detailed = {
                        'raw_ctc_text': standalone,
                        'repaired_text': standalone,
                        'text': standalone,
                        'repair_applied': False,
                        'confidence': {
                            'min_char_prob': 1.0,
                            'mean_char_prob': 1.0,
                            'min_margin': 1.0,
                            'uncertain': False,
                            'char_confidences': [],
                        },
                        'uncertain': False,
                        'anomalies': [],
                    }
                    conf_meta = detailed['confidence']
                else:
                    sx1 = max(0, int(punct_info.get('stem_x1', 0)))
                    sx2 = min(crop.width, int(punct_info.get('stem_x2', crop.width)))
                    trimmed_crop = None
                    try:
                        if (sx1 > 0 or sx2 < crop.width) and (sx2 - sx1) >= 10:
                            trimmed_crop = crop.crop((sx1, 0, sx2, crop.height))
                            ocr_input = trimmed_crop
                        else:
                            ocr_input = crop
                        detailed = self.recognize_word_crop_detailed(ocr_input)
                    finally:
                        if trimmed_crop is not None:
                            trimmed_crop.close()

                    stem_text = detailed['text']
                    lead_p = punct_info.get('leading_punct', '')
                    trail_p = punct_info.get('trailing_punct', '')
                    if stem_text:
                        recognized_word = f"{lead_p}{stem_text}{trail_p}"
                    else:
                        recognized_word = f"{lead_p}{trail_p}".strip()
                    conf_meta = detailed['confidence']

                if punct_info.get('detected_marks'):
                    for mk in punct_info['detected_marks']:
                        recognized_punctuation.append({
                            'line_idx': int(line['line_idx']),
                            'word_idx': int(word_item['word_idx']),
                            'word': recognized_word,
                            **mk,
                        })

                word_info = {
                    'word_idx': word_item['word_idx'],
                    'bbox': word_item['bbox'],
                    'text': recognized_word,
                    'raw_ctc_text': detailed['raw_ctc_text'],
                    'repaired_text': detailed['repaired_text'],
                    'repair_applied': detailed['repair_applied'],
                    'confidence': conf_meta['min_char_prob'],
                    'mean_char_confidence': conf_meta['mean_char_prob'],
                    'min_margin': conf_meta['min_margin'],
                    'uncertain': detailed['uncertain'],
                    'anomalies': detailed['anomalies'],
                }
                if punct_info.get('detected_marks'):
                    word_info['recognized_punctuation'] = punct_info['detected_marks']
                if debug:
                    word_info['crop_size'] = list(crop.size)
                    word_info['char_confidences'] = conf_meta['char_confidences']
                    
                line_words.append(word_info)
                if recognized_word:
                    line_raw_tokens.append(recognized_word)
                total_words_count += 1
                word_item['crop'] = None
                
            # Experimental Word Re-Fusion Pass (Disabled by default unless explicitly enabled)
            refusion_active = is_word_refusion_enabled(enable_word_refusion)
            line_fusion_events = []
            if refusion_active and len(line_words) > 1:
                line_words, line_fusion_events = self.refuse_adjacent_word_segments(
                    page_img=page_img,
                    line_bbox=line['bbox'],
                    base_words=line_words
                )
                line_raw_tokens = [w['text'] for w in line_words if w.get('text')]

            for w in line_words:
                w.pop('crop', None)
                if w.get('text'):
                    if 'confidence' in w:
                        all_min_confs.append(float(w['confidence']))
                    if w.get('uncertain'):
                        uncertain_words_count += 1

            # Assemble line with combining-mark safety and NFC normalization
            line_str = self.assemble_line_words(line_raw_tokens)
            line_anomalies = validate_tamil_unicode_sequence(line_str)
            line_data = {
                'line_idx': line['line_idx'],
                'bbox': line['bbox'],
                'line_text': line_str,
                'starts_paragraph': bool(line.get('starts_paragraph', line_pos == 0)),
                'paragraph_idx': int(line.get('paragraph_idx', 0)),
                'words': line_words,
                'anomalies': line_anomalies,
                'uncertain_words': sum(1 for w in line_words if w.get('uncertain')),
            }
            if line_fusion_events:
                line_data['fusion_events'] = line_fusion_events
            structured_lines.append(line_data)

        # Assemble paragraph-structured original OCR text preserving '\n\n' at detected paragraph breaks
        para_blocks: List[str] = []
        current_para_lines: List[str] = []
        for sl in structured_lines:
            ltext = sl['line_text']
            if not ltext:
                continue
            if sl['starts_paragraph'] and current_para_lines:
                para_blocks.append('\n'.join(current_para_lines))
                current_para_lines = [ltext]
            else:
                current_para_lines.append(ltext)
        if current_para_lines:
            para_blocks.append('\n'.join(current_para_lines))
        assembled_full_text = unicodedata.normalize('NFC', '\n\n'.join(para_blocks))

        # Stage B: Optional contextual Tamil punctuation restoration (keeps original_text separate)
        restoration = restore_tamil_punctuation(assembled_full_text, structured_lines=structured_lines)
        
        # Attach lightweight quality assessment computed directly from segmented lines
        # (avoids redundant full-page re-binarization and re-segmentation on large images)
        if structured_lines:
            line_heights = [int(sl['bbox'][3]) for sl in structured_lines]
            median_h = float(np.median(line_heights))
            if median_h < 20.0:
                q_status = 'severe_low_res'
                q_warning = (
                    f"Severe low-resolution handwriting detected (estimated median line height: {int(round(median_h))} px). "
                    "Text strokes are extremely small, which may cause Tamil characters or vowel marks to be misrecognized. "
                    "For better results, take a closer, well-lit photograph and keep the text in focus. You can still continue with this image."
                )
            elif 20.0 <= median_h < 30.0:
                q_status = 'caution_low_res'
                q_warning = (
                    f"Low-resolution handwriting detected (estimated median line height: {int(round(median_h))} px). "
                    "Some text lines are very small, so Tamil characters or vowel marks may be misrecognized. "
                    "For better results, take a closer, well-lit photograph and keep the text in focus. You can still continue with this image."
                )
            else:
                q_status = 'good'
                q_warning = None
            preflight_assessment = {
                'line_count': len(structured_lines),
                'line_heights': line_heights,
                'median_line_height': median_h,
                'quality_status': q_status,
                'warning': q_warning,
                'can_proceed': True
            }
        else:
            preflight_assessment = {
                'line_count': 0,
                'line_heights': [],
                'median_line_height': 0.0,
                'quality_status': 'no_text_detected',
                'warning': (
                    "No clear text lines detected. Please ensure the document is clearly visible, "
                    "oriented right-side up, and well-lit. You can still continue with this image."
                ),
                'can_proceed': True
            }

        # Aggregate document-level anomalies
        doc_anomalies = []
        for s_line in structured_lines:
            for anom in s_line['anomalies']:
                doc_anomalies.append({
                    'line_idx': s_line['line_idx'],
                    **anom
                })
        
        mean_word_conf = round(float(np.mean(all_min_confs)), 4) if all_min_confs else None
        result = {
            'full_text': assembled_full_text,
            'original_text': assembled_full_text,
            'enhanced_text': restoration['enhanced_text'],
            'total_lines': len(structured_lines),
            'total_words': sum(len(sl['words']) for sl in structured_lines),
            'lines': structured_lines,
            'image_size': [page_img.width, page_img.height],
            'preflight': preflight_assessment,
            'anomalies': doc_anomalies,
            'uncertain_words_count': int(uncertain_words_count),
            'mean_word_confidence': mean_word_conf,
            'recognized_punctuation': recognized_punctuation,
            'punctuation_restoration': {
                'handwritten_count': len(recognized_punctuation),
                'handwritten_marks': recognized_punctuation,
                'restored_count': restoration['restored_count'],
                'restored_marks': restoration['restored_marks'],
            },
            'enhanced_segmentation': self.enhanced_segmentation,
            'enhanced_preprocessing': self.enhanced_preprocessing,
            'confidence_disclaimer': (
                "Word confidence reflects uncalibrated CTC softmax margins; "
                "high confidence does not guarantee ground-truth spelling accuracy."
            ),
        }
        
        return result
