# Unicode Anomaly & Full-Page Regression Investigation Report (Phases 1 & 2)

- **Investigation Artifact:** `experiments/tamil_ocr_complete_optimization/metrics/unicode_anomaly_deep_trace.json`
- **Visual Word Crops Inspected:** `visualizations/anomaly_crops/U17_SMP_003_L4_W0.png`, `U17_SMP_006_L0_W4.png`, `U17_SMP_006_L2_W0.png`, `U17_SMP_006_L3_W2.png`, `U17_SMP_009_L1_W2.png`
- **Pipeline Stages Traced:** Otsu Binarization -> Enhanced Segmentation -> Crop Extraction -> Candidate D + `BILINEAR` Resize (`H=64`) -> `TamilCRNN` (`BiLSTM`) -> CTC Logits -> `ctc_greedy_decode` -> `repair_geminate_virama` -> Unicode `NFC` normalization -> `validate_tamil_unicode_sequence`.

---

## 1. Root-Cause Findings per Anomaly & Regression

All `5` full-page anomalies on Fine-Tuned M1 + Enhanced Segmentation (`Pop A: 4`, `Pop B: 5`) and the `U17_SMP_009` exact-line regression originated strictly inside **out-of-domain CRNN neural character classification / CTC emission frames** — **NOT** inside segmentation clipping, crop boundaries, `repair_geminate_virama`, or NFC normalization (`raw_before_nfc == after_ctc_greedy_decode == after_repair_geminate_virama == after_nfc` for every anomalous token).

| Sample & Word | Crop (`WxH`) & Segmentation Status | Ground Truth | Original M1 (Enhanced Seg) | Fine-Tuned M1 (Enhanced Seg) | Exact Offending Codepoints & Root Cause in CTC Logits |
|---|---|---|---|---|---|
| **`U17_SMP_003 L4W0`** | `[103 x 60]` Intact, unclipped | `அதில்` | `அரில்` *(0 anom)* | **`அில்`** *(`INVALID_VOWEL_COMBINATION`)* | `அ(U+0B85) + ி(U+0BBF)`: At `t=15`, Original M1 emitted `ர(0.341), த(0.297), ந(0.181)`; Fine-Tuned M1 gave `<blank> > 0.5` at `t=15`, skipping the consonant and jumping to `t=18: ி(1.000)`. |
| **`U17_SMP_006 L0W4`** | `[1002 x 227]` Intact, full word | `பொருளிலார்க்கு` *(joined tail `பொ...`)* | `பொளத` *(0 anom)* | **`பொிளத`** *(`MULTIPLE_VOWEL_SIGNS`)* | `ொ(U+0BCA) + ி(U+0BBF)`: At `t=34` (between `பொ` and `ள`), Fine-Tuned M1 emitted `ி(0.773)` vs `<blank>(0.216)` while missing base consonant `ல`/`ள`/`ர` for `ளி`. |
| **`U17_SMP_006 L2W0`** | `[881 x 252]` Intact, unclipped | `செய்வானை` | `டெய்வானை` *(0 anom)* | **`எெல்வானை`** *(`INVALID_VOWEL_COMBINATION`)* | `எ(U+0B8E) + ெ(U+0BC6)`: Visually left-to-right ligature `[ெ][ச]` at `t=0` scored **`எ(0.700)`** vs `ட(0.116)` followed at `t=1` by dependent **`ெ(0.513)`** (`<blank>=0.417`). |
| **`U17_SMP_006 L3W2`** | `[403 x 203]` Intact, unclipped | `செயல்` | **`எெல்`** *(1 anom)* | **`எெயல்`** *(`INVALID_VOWEL_COMBINATION`)* | `எ(U+0B8E) + ெ(U+0BC6)`: Same `[ெ][ச]` visual ligature confusion at `t=0: எ(0.452)` -> `t=1: ெ(0.890)`, though Fine-Tuned M1 recovered `ய(0.757)` at `t=20`. |
| **`U17_SMP_009 L1W2`** | `[46 x 24]` Low-res `22px` web snippet | `உலகு` | `உலரு` *(0 anom)* | **`உலாு`** *(`MULTIPLE_VOWEL_SIGNS`)* | `ா(U+0BBE) + ு(U+0BC1)`: At `t=23` on blurred `கு`, Fine-Tuned M1 preferred **`ா(0.421)`** over `ர(0.245)` and `த(0.188)`, then emitted `t=26: ு(0.487)` vs `<blank>(0.465)`. |
| **`U17_SMP_009 L2`** *(Pop B Exact Line `6->5`)* | `[240 x 135]` Low-res web snippet | `திருக்குறள்` | **`திருக்குறள்`** *(exact)* | **`தருக்குறள்`** *(0 anom)* | On `24px`-tall thumbnail `தி`, Fine-Tuned M1 missed faint `ி` diacritic (`தருக்குறள்`), accounting for Pop B Exact Line Match `6/21 -> 5/21` *(Pop A exact lines remained unchanged at `5/18`)*. |

---

## 2. Controlled Evaluation of Lexicon-Free Orthographic FSM CTC Decoding

Tested an experimental lexicon-free finite-state CTC beam decoder (`fsm_ctc_decode`, masking invalid combining transitions after vowels/combining signs without deleting characters by regex or using any word dictionary) across Population B (`21` lines):
- **Baseline Fine-Tuned Greedy CTC:** `Pop B CER = 10.19%`, `Exact Lines = 5 / 21`, `Anomalies = 5`.
- **FSM Constrained CTC Beam Search:** `Pop B CER = 10.77%` *(`+0.58 pp` worse!)*, `Exact Lines = 5 / 21`, `Anomalies = 0`.
- **Why Rejected per Section 4 Rules:**
  1. When the true base consonant (`த`, `ச`, `க`) was absent from CTC top probabilities, masking the invalid combining mark fell back to `<blank>` or an unrelated consonant (`உலாு -> உலா`, `பொிளத -> பொளத`), functioning effectively as vowel-sign deletion without fixing underlying words.
  2. Beam probability summation distorted valid sequences (`எழுத்தெல்லாம் -> எழுந்தெல்லாம்`, `வினைந்ாடிக் -> வினைந்டிக்`), degrading full-page CER (`10.19% -> 10.77%`).
  3. Therefore, per Section 4 (*"If no safe correction is justified, leave the recognition result unchanged and document the unresolved error"*), greedy CTC recognition outputs are preserved unmodified alongside the non-destructive `validate_tamil_unicode_sequence()` diagnostic flag.
