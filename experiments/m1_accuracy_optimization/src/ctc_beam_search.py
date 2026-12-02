"""CTC Prefix Beam Search decoder for TamilCRNN M1 experiments."""

import math
import unicodedata
from typing import Dict, List, Tuple

import torch
import numpy as np

from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama


def _logsumexp2(a: float, b: float) -> float:
    if a == -math.inf:
        return b
    if b == -math.inf:
        return a
    if a > b:
        return a + math.log1p(math.exp(b - a))
    return b + math.log1p(math.exp(a - b))


def ctc_prefix_beam_search(
    logits: torch.Tensor,
    vocab: TamilCTCCharacterVocabulary,
    beam_width: int = 3,
    blank_idx: int = 0,
    apply_virama_repair: bool = True,
) -> List[str]:
    """
    CTC prefix beam search over logits of shape (T, B, C) or (B, T, C).
    Tracks (p_blank, p_non_blank) per prefix in log-space.
    """
    if logits.dim() == 3 and logits.size(0) != logits.size(1):
        logits_b_first = logits.permute(1, 0, 2)
    elif logits.dim() == 2:
        logits_b_first = logits.unsqueeze(0)
    else:
        logits_b_first = logits

    log_probs = torch.log_softmax(logits_b_first, dim=-1).cpu().numpy()  # (B, T, C)
    results: List[str] = []

    for b_idx in range(log_probs.shape[0]):
        seq_lp = log_probs[b_idx]  # (T, C)
        T, C = seq_lp.shape
        # beams maps prefix_tuple -> (log_p_blank, log_p_non_blank)
        beams: Dict[Tuple[int, ...], Tuple[float, float]] = {(): (0.0, -math.inf)}

        # Top-K token pruning per time-step improves CPU speed significantly without losing active paths
        top_k_per_step = min(C, max(beam_width * 3, 10))

        for t in range(T):
            step_lp = seq_lp[t]
            next_beams: Dict[Tuple[int, ...], Tuple[float, float]] = {}

            top_indices = np.argpartition(step_lp, -top_k_per_step)[-top_k_per_step:]
            if blank_idx not in top_indices:
                top_indices = np.append(top_indices, blank_idx)

            for prefix, (p_b, p_nb) in beams.items():
                p_total = _logsumexp2(p_b, p_nb)

                # Extend with blank
                nb_p_b, nb_p_nb = next_beams.get(prefix, (-math.inf, -math.inf))
                nb_p_b = _logsumexp2(nb_p_b, p_total + float(step_lp[blank_idx]))
                next_beams[prefix] = (nb_p_b, nb_p_nb)

                last_tok = prefix[-1] if prefix else None
                for c in top_indices:
                    c_int = int(c)
                    if c_int == blank_idx:
                        continue
                    lp_c = float(step_lp[c_int])

                    if c_int == last_tok:
                        # Case 1: stay at same prefix (only non-blank -> non-blank merges without separator)
                        same_b, same_nb = next_beams.get(prefix, (-math.inf, -math.inf))
                        same_nb = _logsumexp2(same_nb, p_nb + lp_c)
                        next_beams[prefix] = (same_b, same_nb)

                        # Case 2: emit new repeat after a blank -> extends prefix by c_int
                        ext = prefix + (c_int,)
                        ext_b, ext_nb = next_beams.get(ext, (-math.inf, -math.inf))
                        ext_nb = _logsumexp2(ext_nb, p_b + lp_c)
                        next_beams[ext] = (ext_b, ext_nb)
                    else:
                        ext = prefix + (c_int,)
                        ext_b, ext_nb = next_beams.get(ext, (-math.inf, -math.inf))
                        ext_nb = _logsumexp2(ext_nb, p_total + lp_c)
                        next_beams[ext] = (ext_b, ext_nb)

            # Prune to top beam_width prefixes
            scored = sorted(
                next_beams.items(),
                key=lambda kv: _logsumexp2(kv[1][0], kv[1][1]),
                reverse=True,
            )[:beam_width]
            beams = dict(scored)

        best_prefix = max(beams.items(), key=lambda kv: _logsumexp2(kv[1][0], kv[1][1]))[0]
        raw_str = vocab.decode(list(best_prefix))
        if apply_virama_repair:
            raw_str = repair_geminate_virama(raw_str.strip())
        results.append(unicodedata.normalize("NFC", raw_str))

    return results
