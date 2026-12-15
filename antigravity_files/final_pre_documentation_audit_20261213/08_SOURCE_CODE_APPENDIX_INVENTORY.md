# 08 — Curated Source-Code Appendix Inventory (`Phase E5`)

**Selection Criterion:** Active application entrypoint, core OCR engine, preprocessing, page/word segmentation, punctuation, CTC decoding, vocabulary/Unicode repair, exporters, frontend UI, training/dataset reference scripts, and deployment/server configuration (`19` essential files totaling `6,338` lines). Unit tests, binary checkpoints/fonts, and historical experiment logs are intentionally excluded from verbatim code appendices.

| # | File Path | Lines | Subsystem | Role & Academic Relevance |
|---|---|---:|---|---|
| 1 | `app/main.py` | `934` | Backend API / Security | Flask application, pre-decompression `Image.draft()` optimization, bomb guards, lazy singleton M1 loader, locks (`_ocr_init_lock`, `_ocr_processing_lock`), `/api/ocr/*` & `/api/export/*` routes, security headers, error sanitization. |
| 2 | `app/unicode_converter.py` | `556` | Unicode & Export Engine | UTF-8 NFC TXT exporter, OpenXML complex-script `Nirmala UI` DOCX generator, Matplotlib A4 `NotoSansTamil-Regular.ttf` PDF exporter with GSUB `/ToUnicode` CMap repair & thread-safe `StyleFlags` compatibility guard. |
| 3 | `app/__init__.py` | `3` | Package Metadata | Flask application package marker. |
| 4 | `app/templates/index.html` | `124` | Frontend UI | Responsive two-panel Tamil OCR upload/preview/warning/editable-output/export HTML template. |
| 5 | `app/static/js/app.js` | `518` | Frontend Controller | File selection validation, `AbortController`-managed preflight + OCR fetches, live `#tamil-editor` character/word/line counter, copy-to-clipboard, and TXT/DOCX/PDF download triggers. |
| 6 | `app/static/css/style.css` | `488` | Frontend Styling | Desktop/mobile layout styling, responsive typography, alert banners, and accessibility states. |
| 7 | `src/models/crnn.py` | `83` | Deep Learning Model | `TamilCRNN` architecture definition (4-stage VGG CNN + `Linear(512, 256)` + 2-layer BiLSTM `hidden_size=256` + 73-class CTC head). |
| 8 | `src/ocr/full_page_ocr.py` | `903` | Full-Page OCR Pipeline | Word-crop normalization (`H=64`), batch/word CRNN inference, evidence-gated duplicate-virama suppression, Phase 8 bounded word refusion, Unicode NFC assembly, anomaly validator, and confidence telemetry. |
| 9 | `src/ocr/page_segmentation.py` | `896` | Computer Vision / Layout | Otsu binarization, horizontal ruling suppression, border artifact filtering, projection + valley line segmentation, bounded line crops, paragraph detection, and adaptive word segmentation. |
| 10 | `src/ocr/punctuation.py` | `508` | Punctuation Processing | Stage A geometric handwritten punctuation detector (`.`, `,`, `:`, `-`, `...`, `"`) and Stage B contextual Tamil punctuation restoration. |
| 11 | `src/inference/ctc_decoder.py` | `210` | CTC Decoding & Metrics | `ctc_greedy_decode`, uncalibrated `compute_ctc_word_confidence`, Levenshtein CER/WER, and exact-match evaluation helpers. |
| 12 | `src/data/vocab.py` | `187` | Tamil Vocabulary & Orthography | `TamilCTCCharacterVocabulary` (`73` classes, blank `0`), NFC encode/decode, and `repair_geminate_virama`. |
| 13 | `src/data/dataset.py` | `313` | Dataset Pipeline *(Optional Training)* | `TamilWordDataset` archive loader (`tamil_word_dataset.zip`) and `pad_collate_fn` used for CRNN training/evaluation. |
| 14 | `src/training/train_crnn.py` | `372` | Model Training *(Optional Training)* | CTC training loop reference used to train the base M1 CRNN checkpoint. |
| 15 | `gunicorn.conf.py` | `36` | WSGI Configuration | Single-worker `workers=1`, `threads=2`, `timeout=120` configuration. |
| 16 | `android_server.sh` | `178` | Local Android Lifecycle | Bounded-thread (`TORCH_NUM_THREADS=1`) Termux start/stop/status/logs helper script (`127.0.0.1:8000`). |
| 17 | `requirements.txt` | `11` | Runtime Dependencies | Minimal inference & export runtime dependencies (`torch`, `Flask`, `Pillow`, `scipy`, `matplotlib`, `fonttools`, `python-docx`). |
| 18 | `requirements-dev.txt` | `12` | Test Dependencies | Desktop verification dependencies (`pytest`, `pypdfium2`, conditional `pdfplumber`). |
| 19 | `requirements-training.txt` | `6` | Training Dependencies | Optional model training dependencies (`sympy`, `torchvision`, `scikit-learn`, `h5py`). |
