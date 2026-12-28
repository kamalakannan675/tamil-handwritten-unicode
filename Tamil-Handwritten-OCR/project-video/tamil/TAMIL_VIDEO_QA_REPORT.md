# Tamil Video QA & Comparison Report

**Date:** 2026-12-28  
**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Repository:** https://github.com/kamalakannan675/tamil-handwritten-unicode  
**Release:** https://github.com/kamalakannan675/tamil-handwritten-unicode/releases/tag/v1.0.0-windows

---

## 1. Original English vs. New Tamil Video Comparison

| Property | Original English Video | New Tamil Video |
|---|---|---|
| **Path** | `project-video/final/Tamil_Handwritten_OCR_Project_Explainer.mp4` | `project-video/tamil/Tamil_Handwritten_OCR_Project_Explainer_Tamil.mp4` |
| **File Size** | `48,711,260` bytes (`46.45 MB`) | `55,892,619` bytes (`53.30 MB`) |
| **SHA-256** | `D53C106BC4485DA0460463D510C87CAFEBA8FC83F0C9B23F6A8ED1DAC2126F56` | `7D335DA954F5C558B3D69ECD327BFF085233B0206C74CD7AB1825B0CCB9F2254` |
| **Duration** | `00:03:23.70` (`203.70 s`) | `00:04:23.33` (`263.33 s`) |
| **Resolution / Aspect** | `1920 × 1080` (`16:9`, progressive) | `1920 × 1080` (`16:9`, progressive) |
| **Frame Rate** | `30 fps` | `30 fps` |
| **Video Codec** | H.264 High (`avc1`, `yuv420p`, `1709 kb/s`) | H.264 High (`avc1`, `yuv420p`, `1495 kb/s`) |
| **Audio Codec** | AAC-LC (`48000 Hz`, stereo, `194 kb/s`) | AAC-LC (`48000 Hz`, stereo, `194 kb/s`) |
| **TTS Provider & Voice** | Microsoft Neural TTS (`edge-tts`) — `en-US-AndrewNeural` | Microsoft Neural TTS (`edge-tts`) — `ta-IN-ValluvarNeural` (Tamil India Male) |
| **Overall Bitrate** | `1913 kb/s` | `1698 kb/s` |
| **Original Video Preserved** | **YES (byte-for-byte unchanged, verified SHA-256 match)** | Built from silent `project-video/scenes/scene_01..12.mp4` |

---

## 2. Scene-by-Scene Duration & Sync Table

Natural spoken Tamil narration is ~25–30% longer than English for the same technical content. Rather than dropping technical facts or speeding up speech unnaturally, each silent 1080p 30 FPS scene clip was smoothly retimed (`setpts`, preserving every frame and visual order) to match its normalized Tamil narration track.

| Scene | Title | English Clip (s) | Tamil Speech (s) | Retime Ratio | Tamil Clip (s) |
|---|---|---:|---:|---:|---:|
| `scene_01` | Opening Title | `16.06` | `19.51` | `1.271x` | `20.43` |
| `scene_02` | The Problem | `11.24` | `15.68` | `1.462x` | `16.43` |
| `scene_03` | Step 01 — User Input | `16.66` | `20.76` | `1.291x` | `21.53` |
| `scene_04` | Backend Receives Image | `16.47` | `18.82` | `1.188x` | `19.57` |
| `scene_05` | Step 02 — Image Processing & Segmentation | `18.66` | `20.73` | `1.151x` | `21.50` |
| `scene_06` | Step 03 — TamilCRNN Neural Network | `24.18` | `31.35` | `1.328x` | `32.07` |
| `scene_07` | Step 04 — CTC Decoding | `16.50` | `19.94` | `1.254x` | `20.70` |
| `scene_08` | Step 05 — Tamil Unicode Conversion | `20.31` | `25.73` | `1.304x` | `26.47` |
| `scene_09` | Step 06 — Final Editable Output | `16.25` | `19.12` | `1.223x` | `19.90` |
| `scene_10` | Export Functionality | `16.28` | `19.40` | `1.238x` | `20.13` |
| `scene_11` | Complete System Architecture | `18.47` | `24.31` | `1.357x` | `25.07` |
| `scene_12` | Closing | `12.62` | `17.96` | `1.546x` | `19.53` |

---

## 3. QA Verification Results

| Check | Result | Evidence |
|---|---|---|
| **Original English MP4 preserved** | **PASS** | `48,711,260` bytes, SHA-256 unchanged |
| **Tamil MP4 exists & non-zero** | **PASS** | `55,892,619` bytes (`53.30 MB`) |
| **FFmpeg full decode check** | **PASS** | `ffmpeg -v error -f null -` exit code `0`, `0` errors |
| **Stream / codec probe** | **PASS** | `1920×1080`, `30 fps`, H.264 High `yuv420p`, AAC `48000 Hz` stereo `194 kb/s` |
| **Zero English narration leak** | **PASS (by construction)** | Muxed strictly from silent video tracks + 12 Tamil `ta-IN-ValluvarNeural` WAVs + fresh `ambient_bed_ta.wav` + SFX; original English MP4 audio stream was never read |
| **Audio level / clipping check** | **PASS** | `volumedetect`: `mean_volume: -18.8 dB`, `max_volume: -3.4 dB` (no clipping, healthy headroom; each clip loudness-normalized via `loudnorm=I=-16:TP=-1.5:LRA=11`) |
| **Visual frame comparison** | **PASS** | Extracted and visually inspected 6 frames directly from Tamil MP4 (`ta_scene_01`, `03`, `06`, `07`, `09`, `11`) — identical 12-scene sequence, real UI screenshots, real `sample_1.jpg` outputs, crisp `NotoSansTamil-Regular.ttf` rendering |
| **Script technical parity** | **PASS** | Verified scene-by-scene parity with `narration_script.md` and `TECHNICAL_WORKFLOW.md`; exact English technical terms retained (`OCR`, `Unicode`, `TamilCRNN`, `CNN`, `BiLSTM`, `CTC`, `Flask`, `Python`, `API`, `TXT`, `DOCX`, `PDF`, etc.); zero unsupported claims added |
| **Subjective human listening** | **NOT VERIFIED (environment limitation)** | No audio playback device available for subjective listening in this headless environment; a native Tamil speaker should perform a quick final listen-through to confirm preferred acronym pronunciation (`Tamil CRNN`, `BiLSTM`, `CTC`, `NFC`) |
