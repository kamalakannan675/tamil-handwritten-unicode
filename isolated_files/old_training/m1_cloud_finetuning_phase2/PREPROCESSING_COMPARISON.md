# Preprocessing Comparison Report (Phase 2 Reference)

- **Model Constraint:** Locked `TamilCRNN` M1 (`checkpoints/crnn/best_model.pt`, `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`), trained with `Image.Resampling.BILINEAR`.

---

## Measured Comparison (`src/ocr/full_page_ocr.py` Unchanged)

No preprocessing transform outperformed `candidate_d_bilinear` without regressing held-out clean words or violating tight word-box training alignment:

| Preprocessing Variant | Pop A CER | Pop A WER | `val_500` Exact | `test_500` Exact | Verdict |
|---|---:|---:|---:|---:|---|
| **`candidate_d_bilinear` (Retained Production)** | `16.85%` *(baseline seg)* / `12.53%` *(enhanced seg)* | `78.95%` -> `52.63%` | `87.00%` | `86.60%` | **Retain** — matches M1 training distribution |
| `preproc_pad_x4` | `27.65%` | `80.70%` | — | — | **Rejected** — horizontal padding shrinks glyphs vs `H=64` |
| `candidate_d_bicubic` | `15.98%` *(baseline seg)* | `75.44%` | `87.20%` | `84.60%` *(-2.00%)* | **Rejected** — sharpens gradients away from M1 `BILINEAR` weights without GPU fine-tuning |
| `gentle_1_99_bicubic` | `15.77%` *(baseline seg)* | `75.44%` | `87.00%` | `85.80%` *(-0.80%)* | **Rejected** — held-out `test_500` regression without paired fine-tuning |
