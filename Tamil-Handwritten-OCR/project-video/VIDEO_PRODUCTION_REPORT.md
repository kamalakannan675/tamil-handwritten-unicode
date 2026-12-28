# Video Production Report — Tamil Handwritten OCR Technical Explainer

**Date:** 2026-12-28  
**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Repository:** https://github.com/kamalakannan675/tamil-handwritten-unicode  
**Windows Release:** https://github.com/kamalakannan675/tamil-handwritten-unicode/releases/tag/v1.0.0-windows

---

## 1. Final Output Specifications (FFmpeg Verified)

| Property | Verified Value |
|---|---|
| **Output File** | `project-video/final/Tamil_Handwritten_OCR_Project_Explainer.mp4` |
| **File Size** | `48,711,260` bytes (`46.45 MB`) |
| **SHA-256** | `D53C106BC4485DA0460463D510C87CAFEBA8FC83F0C9B23F6A8ED1DAC2126F56` |
| **Duration** | `00:03:23.70` (`203.70 s` — within 2:30–3:30 target) |
| **Resolution / Aspect** | `1920 × 1080` (`16:9`, progressive) |
| **Frame Rate** | `30 fps` (exact) |
| **Video Codec** | H.264 (`avc1`, High profile, `yuv420p`, `1709 kb/s`) |
| **Audio Codec** | AAC-LC (`mp4a`, `48000 Hz`, stereo, `194 kb/s`) |
| **Overall Bitrate** | `1913 kb/s` (`+faststart` enabled) |
| **Decode Integrity** | **PASS** (`ffmpeg -v error -f null -` exit code `0`, `0` errors) |
| **Original App Files** | **Preserved** (`git diff --stat Tamil-Handwritten-OCR` empty) |

---

## 2. Production Toolchain (Actual Tools Used)

- **UI Screenshots:** Live unmodified Flask app (`app/main.py`) automated via **Playwright `1.66.1`** + installed **Google Chrome** (`--headless`, `--disable-gpu`).
- **Real OCR Intermediate Extraction:** Direct execution of production **TamilCRNN M1** (`best_model_finetuned_inference_only.pt`, `73` tokens) on `samples/600dpi_full_page_samples/sample_1.jpg`.
- **HarfBuzz-Shaped 1080p Visual Plates:** HTML5 / CSS3 / SVG rendered via headless **Google Chrome** with bundled `NotoSansTamil-Regular.ttf` (native HarfBuzz Tamil shaping, zero broken glyphs).
- **30 FPS Motion Compositing:** Custom Python + NumPy + Pillow frame renderer (`antigravity_files/generated_scripts/build_video.py`) producing smooth Ken Burns motion, animated data packets, progressive stage reveals, neural activation pulses, CTC scanning cursor, cross-dissolves, and progress bar.
- **Narration Voice:** Microsoft Neural TTS via **`edge-tts 7.4.3`** (`en-US-AndrewNeural`, rate `-4%`, pitch `-1Hz`).
- **Music & SFX:** Royalty-free ambient technology chord pad and soft transition/pulse chimes synthesized directly in NumPy/SciPy (`ambient_bed.wav`, `sfx_transition.wav`, `sfx_pulse.wav`).
- **Video/Audio Encoding & Muxing:** **FFmpeg** bundled via `imageio-ffmpeg 0.8.2` (`libx264` + `aac` + `alimiter`).

---

## 3. Scene Timeline (12 Scenes, 203.70 s Total)

| Scene | Title | Start (s) | Duration (s) | Individual Clip |
|---|---|---:|---:|---|
| `scene_01` | Opening Title | `0.00` | `16.06` | `scenes/scene_01.mp4` |
| `scene_02` | The Problem | `16.06` | `11.24` | `scenes/scene_02.mp4` |
| `scene_03` | Step 01 — User Input | `27.30` | `16.66` | `scenes/scene_03.mp4` |
| `scene_04` | Backend Receives Image | `43.96` | `16.47` | `scenes/scene_04.mp4` |
| `scene_05` | Step 02 — Image Processing & Segmentation | `60.43` | `18.66` | `scenes/scene_05.mp4` |
| `scene_06` | Step 03 — TamilCRNN Neural Network | `79.09` | `24.18` | `scenes/scene_06.mp4` |
| `scene_07` | Step 04 — CTC Decoding | `103.27` | `16.50` | `scenes/scene_07.mp4` |
| `scene_08` | Step 05 — Tamil Unicode Conversion | `119.77` | `20.31` | `scenes/scene_08.mp4` |
| `scene_09` | Step 06 — Final Editable Output | `140.08` | `16.25` | `scenes/scene_09.mp4` |
| `scene_10` | Export Functionality | `156.33` | `16.28` | `scenes/scene_10.mp4` |
| `scene_11` | Complete System Architecture | `172.61` | `18.47` | `scenes/scene_11.mp4` |
| `scene_12` | Closing | `191.08` | `12.62` | `scenes/scene_12.mp4` |

---

## 4. Real Data & Technical Accuracy Checks

- **Real Sample Used:** `samples/600dpi_full_page_samples/sample_1.jpg` (`4960×7014` → `draft(1/2)` `2480×3507` → `LANCZOS` `1556×2200`).
- **Real Segmentation:** `15` lines detected, `71` word crops, `560` characters in output textarea.
- **Real Word Crop & Tensor:** `சிறிய` (line `0`, word `0`), tensor shape `(1, 1, 64, 108)`, `T = 27` timesteps.
- **Real CTC Greedy Decode:** Kept token IDs `[17, 39, 29, 39, 27]` (`ச` `ி` `ற` `ி` `ய` → **`சிறிய`**, probabilities `0.9997–1.0000`).
- **Real Stage A vs Stage A+B Punctuation Diff:** Shown directly from `original_text` vs `enhanced_text` (`கடும் மழைபெய்தது` → `கடும் மழைபெய்தது.`, `நமக்கு வ கூறுவது` → `நமக்கு வ கூறுவது,`).
- **No Fabricated Claims:** Explicitly states no legacy Bamini conversion, no retired `uTHCDNet` usage, and CPU-only PyTorch `2.14.0+cpu` execution.

---

## 5. Quality Assurance Summary

1. **Stream & Codec Probe:** Confirmed exact `1920×1080`, `30 fps`, H.264 `yuv420p`, AAC `48 kHz` stereo, `203.70 s`.
2. **Full Decode Check:** Passed with exit code `0` and zero FFmpeg errors.
3. **Visual Inspection of Encoded MP4 Frames:** Visually inspected 6 frames extracted directly from the final MP4 (`qa_01_title.png`, `qa_02_ui_upload.png`, `qa_03_seg.png`, `qa_04_crnn.png`, `qa_05_ctc.png`, `qa_06_arch.png`) — all Tamil glyphs render cleanly with `NotoSansTamil-Regular.ttf`, UI screenshots are crisp and authentic, animations and progress bar render smoothly with zero artifacts.
4. **Known Minor Note:** Standalone combining vowel sign `ி` in isolated CTC token cards displays the standard Unicode dotted-circle base placeholder (`U+25CC`), which is expected typographic behavior for an isolated combining mark; composed Tamil words (`சிறிய`, `சிறிய கதை`, `திருக்குறள்`, etc.) render completely cleanly.
5. **Original Project Integrity:** Verified zero tracked files modified inside `Tamil-Handwritten-OCR/`.
