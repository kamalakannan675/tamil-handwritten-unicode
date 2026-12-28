# Narration Script — Tamil Handwritten OCR Explainer Video

**Target Voice:** Neutral international English (`en-US` / `en-GB` neural academic voice via `edge-tts`)  
**Style:** Clear, calm, confident, suitable for MCA project evaluation  
**Total Estimated Duration:** ~2:55–3:15 (scene durations dynamically match exact synthesized audio + smooth breathing pauses)

---

### Scene 01 — Opening Title (~10–12 s)
> "Handwritten Tamil documents contain valuable information. But converting handwritten content into editable digital text is a challenging task. Our project introduces a system designed to recognize handwritten Tamil and convert it into Unicode text."

### Scene 02 — The Problem (~12–14 s)
> "Traditional manual transcription takes time and effort. Our system aims to automate this process using image processing and deep learning-based handwritten character recognition."

### Scene 03 — Step 01: User Input (~12–15 s)
> "The process begins when the user uploads an image containing handwritten Tamil content through the application's web interface. It supports PNG, JPG, JPEG, and BMP images up to ten megabytes, with a non-blocking pre-flight quality check."

### Scene 04 — Backend Receives the Image (~12–15 s)
> "After the image is uploaded, the frontend sends the request to the Python Flask backend using the document OCR API endpoint. The backend validates the file, safely downscales high-resolution scans, and initiates the OCR processing workflow."

### Scene 05 — Step 02: Image Processing & Segmentation (~18–22 s)
> "Before recognition, the uploaded image passes through Otsu adaptive binarization, notebook ruling-line removal, and border artifact filtering. Horizontal projection profiles split the page into text lines, and adaptive vertical projection separates each line into individual word crops."

### Scene 06 — Step 03: TamilCRNN Neural Network (~22–26 s)
> "At the core of the system is the TamilCRNN model. A four-stage convolutional neural network extracts visual features and compresses height from sixty-four down to one. After linear projection, a two-layer bidirectional LSTM models character patterns in context. The CTC output layer predicts seventy-three token probabilities without requiring character-by-character segmentation."

### Scene 07 — Step 04: CTC Decoding (~16–20 s)
> "The model produces a sequence of frame-level predictions across time steps. The greedy CTC decoder takes the most probable token at each step, collapses consecutive duplicate characters, and removes blank symbols to produce the recognized character sequence."

### Scene 08 — Step 05: Tamil Unicode Conversion (~18–22 s)
> "The recognized token IDs are mapped directly to Tamil Unicode characters using the project's seventy-three-token vocabulary. Post-processing attaches orphaned combining marks, repairs misplaced virama sequences, applies canonical Unicode NFC normalization, and optionally restores sentence punctuation."

### Scene 09 — Step 06: Final Editable Output (~16–20 s)
> "Finally, the recognized Tamil text is returned to the frontend and displayed alongside live line, word, and character counts. Users can review and edit the Unicode output directly inside the browser using the bundled Noto Sans Tamil font."

### Scene 10 — Export Functionality (~12–15 s)
> "Users can copy the text or export it into three supported A4 document formats: UTF-8 plain text, Microsoft Word DOCX with complex-script Tamil typography, and paginated vector PDF with embedded Tamil glyphs."

### Scene 11 — Complete System Architecture (~16–20 s)
> "By combining image processing, page and word segmentation, TamilCRNN deep learning recognition, CTC decoding, and Tamil Unicode normalization, the entire workflow transforms handwritten Tamil documents into editable digital text — running fully offline on Windows."

### Scene 12 — Closing (~10–12 s)
> "Our project demonstrates how deep learning can help bridge the gap between handwritten Tamil documents and digital text, making Tamil content easier to access, edit, and preserve."
