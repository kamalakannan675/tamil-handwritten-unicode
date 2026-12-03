"""Section 6: Trace all 41 non-NFC entries in vocab.txt inside datasets/raw/tamil_word_dataset.zip."""

import json
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
P2_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.vocab import TamilCTCCharacterVocabulary


def codepoints_str(s: str) -> str:
    return " ".join(f"U+{ord(c):04X}" for c in s)


def main():
    zip_path = REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip"
    vocab = TamilCTCCharacterVocabulary(str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"))

    with zipfile.ZipFile(zip_path, "r") as mz:
        raw_vocab = [ln.rstrip("\r\n") for ln in mz.read("vocab.txt").decode("utf-8").splitlines()]
        nfc_vocab = [unicodedata.normalize("NFC", w) for w in raw_vocab]

        split_counts = {s: Counter() for s in ("train", "val", "test")}
        for s in ("train", "val", "test"):
            for ln in mz.read(f"{s}.txt").decode("utf-8").splitlines():
                if "," in ln:
                    vid = int(ln.split(",")[1].strip())
                    split_counts[s][vid] += 1

    non_nfc_rows = []
    nfc_to_vids = defaultdict(list)
    for vid, (raw_w, nfc_w) in enumerate(zip(raw_vocab, nfc_vocab)):
        nfc_to_vids[nfc_w].append((vid, raw_w))
        if raw_w != nfc_w:
            raw_enc = vocab.encode(raw_w)
            nfc_enc = vocab.encode(nfc_w)
            non_nfc_rows.append({
                "vocab_id": vid,
                "raw_word": raw_w,
                "raw_codepoints": codepoints_str(raw_w),
                "nfc_word": nfc_w,
                "nfc_codepoints": codepoints_str(nfc_w),
                "encode_identical": raw_enc == nfc_enc,
                "encoded_token_ids": nfc_enc,
                "counts_by_split": {s: split_counts[s][vid] for s in ("train", "val", "test")},
            })

    collisions = [
        {
            "nfc_word": k,
            "nfc_codepoints": codepoints_str(k),
            "colliding_vocab_entries": [
                {"vocab_id": vid, "raw_word": rw, "raw_codepoints": codepoints_str(rw), "counts": {s: split_counts[s][vid] for s in ("train", "val", "test")}}
                for vid, rw in v
            ],
        }
        for k, v in nfc_to_vids.items() if len(v) > 1
    ]

    summary = {
        "total_raw_vocab": len(raw_vocab),
        "unique_nfc_vocab": len(nfc_to_vids),
        "non_nfc_count": len(non_nfc_rows),
        "all_encode_identically_after_nfc": all(r["encode_identical"] for r in non_nfc_rows),
        "nfc_collision_groups": collisions,
        "non_nfc_entries": non_nfc_rows,
    }
    out_p = P2_ROOT / "metrics" / "unicode_label_audit.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Non-NFC entries: {len(non_nfc_rows)}, Collision groups: {len(collisions)}, All encode identical: {summary['all_encode_identically_after_nfc']}")


if __name__ == "__main__":
    main()
