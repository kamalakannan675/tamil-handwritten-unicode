# தமிழ் விவரிப்பு உரை (Tamil Narration Script)
## Tamil Handwritten Character Recognition and Unicode Conversion System

- **Target Language / Locale:** Tamil (India), `ta-IN`
- **Selected Neural Voice:** `ta-IN-ValluvarNeural` (Microsoft Valluvar Online — Natural Tamil Male, matching the male academic style of the English edition `en-US-AndrewNeural`)
- **Style:** Natural spoken academic Tamil; technical terms, acronyms, model names, and format identifiers retained in English
- **Structure:** Exact 12-scene parity with the original English explainer video (`project-video/narration/narration_script.md`)

---

### Scene 01 — Opening Title (Target ~14–16 s)
> கையால் எழுதப்பட்ட தமிழ் ஆவணங்களில் மதிப்புமிக்க தகவல்கள் உள்ளன. ஆனால், அவற்றை editable digital text ஆக மாற்றுவது சவாலான செயல். கையால் எழுதப்பட்ட தமிழை அடையாளம் கண்டு, Unicode text ஆக மாற்றும் system ஒன்றை எங்கள் project அறிமுகப்படுத்துகிறது.

**Retained English technical terms:** `editable digital text`, `Unicode text`, `system`, `project`

---

### Scene 02 — The Problem (Target ~10–12 s)
> வழக்கமாக கையால் எழுதியதை manual ஆக type செய்வது அதிக நேரமும் உழைப்பும் எடுக்கும். இதை automate செய்ய, எங்கள் system image processing மற்றும் deep learning அடிப்படையிலான OCR தொழில்நுட்பத்தை பயன்படுத்துகிறது.

**Retained English technical terms:** `manual`, `type`, `automate`, `system`, `image processing`, `deep learning`, `OCR`

---

### Scene 03 — Step 01: User Input (Target ~15–17 s)
> முதலில், user தனது கையால் எழுதப்பட்ட தமிழ் image ஐ web interface வழியாக upload செய்கிறார். இது 10 MB வரை உள்ள PNG, JPG, JPEG, மற்றும் BMP formats ஐ support செய்கிறது. மேலும், non-blocking pre-flight quality check உடனே நடைபெறுகிறது.

**Retained English technical terms:** `user`, `image`, `web interface`, `upload`, `MB`, `PNG`, `JPG`, `JPEG`, `BMP`, `formats`, `support`, `non-blocking pre-flight quality check`

---

### Scene 04 — Backend Receives the Image (Target ~15–17 s)
> Image upload ஆனதும், frontend அந்த request ஐ document OCR API endpoint மூலம் Python Flask backend க்கு அனுப்புகிறது. Backend அந்த file ஐ validate செய்து, high-resolution scans ஐ பாதுகாப்பாக downscale செய்து, OCR workflow ஐ தொடங்குகிறது.

**Retained English technical terms:** `Image`, `upload`, `frontend`, `request`, `document OCR API endpoint`, `Python`, `Flask`, `backend`, `file`, `validate`, `high-resolution scans`, `downscale`, `OCR workflow`

---

### Scene 05 — Step 02: Image Processing & Segmentation (Target ~18–20 s)
> அடையாளம் காணும் முன், image ஆனது Otsu adaptive binarization, notebook ruling-line removal, மற்றும் border artifact filtering வழியாக செல்கிறது. பின்னர், horizontal projection profile மூலம் text lines பிரிக்கப்பட்டு, adaptive vertical projection மூலம் தனித்தனி word crops எடுக்கப்படுகின்றன.

**Retained English technical terms:** `image`, `Otsu adaptive binarization`, `notebook ruling-line removal`, `border artifact filtering`, `horizontal projection profile`, `text lines`, `adaptive vertical projection`, `word crops`

---

### Scene 06 — Step 03: TamilCRNN Neural Network (Target ~23–26 s)
> இந்த system இன் மையமாக TamilCRNN model உள்ளது. 4-stage CNN அடுக்கு visual features ஐ பிரித்தெடுத்து, height ஐ 64 இலிருந்து 1 ஆக குறைக்கிறது. Linear projection க்குப் பிறகு, 2-layer BiLSTM எழுத்து வடிவங்களை context உடன் பகுப்பாய்வு செய்கிறது. Character-by-character segmentation இல்லாமலேயே, CTC output layer 73 token probabilities ஐ கணிக்கிறது.

**Retained English technical terms:** `system`, `TamilCRNN`, `model`, `4-stage CNN`, `visual features`, `height`, `Linear projection`, `2-layer BiLSTM`, `context`, `Character-by-character segmentation`, `CTC output layer`, `token probabilities`

---

### Scene 07 — Step 04: CTC Decoding (Target ~15–18 s)
> Model ஒவ்வொரு time step இலும் frame-level predictions ஐ உருவாக்குகிறது. Greedy CTC decoder, ஒவ்வொரு step இலும் அதிக probability உள்ள token ஐ தேர்ந்தெடுத்து, தொடர்ந்து வரும் duplicate எழுத்துக்களை இணைத்து, blank symbols ஐ நீக்கி, இறுதி character sequence ஐ உருவாக்குகிறது.

**Retained English technical terms:** `Model`, `time step`, `frame-level predictions`, `Greedy CTC decoder`, `probability`, `token`, `duplicate`, `blank symbols`, `character sequence`

---

### Scene 08 — Step 05: Tamil Unicode Conversion (Target ~19–22 s)
> அடையாளம் காணப்பட்ட token IDs, 73-token vocabulary மூலம் நேரடியாக தமிழ் Unicode எழுத்துக்களாக மாற்றப்படுகின்றன. Post-processing மூலம் தனித்த combining marks இணைக்கப்படுகின்றன, தவறான virama வரிசைகள் சரிசெய்யப்படுகின்றன, Unicode NFC normalization செய்யப்படுகிறது, மற்றும் தேவையான இடங்களில் sentence punctuation மீட்டமைக்கப்படுகிறது.

**Retained English technical terms:** `token IDs`, `73-token vocabulary`, `Unicode`, `Post-processing`, `combining marks`, `virama`, `Unicode NFC normalization`, `sentence punctuation`

---

### Scene 09 — Step 06: Final Editable Output (Target ~15–17 s)
> இறுதியாக, கண்டறியப்பட்ட தமிழ் text, frontend க்கு அனுப்பப்பட்டு, live line, word, மற்றும் character counts உடன் காட்டப்படுகிறது. உள்ளிடப்பட்ட Noto Sans Tamil font உதவியுடன், user நேரடியாக browser இலேயே இந்த Unicode output ஐ edit செய்யலாம்.

**Retained English technical terms:** `text`, `frontend`, `live line`, `word`, `character counts`, `Noto Sans Tamil font`, `user`, `browser`, `Unicode output`, `edit`

---

### Scene 10 — Export Functionality (Target ~15–17 s)
> User இந்த text ஐ copy செய்யலாம், அல்லது மூன்று A4 document formats இல் export செய்யலாம். அவை: UTF-8 plain TXT, complex-script தமிழ் typography கொண்ட Microsoft Word DOCX, மற்றும் embedded தமிழ் glyphs கொண்ட paginated vector PDF ஆகும்.

**Retained English technical terms:** `User`, `text`, `copy`, `A4 document formats`, `export`, `UTF-8 plain TXT`, `complex-script`, `typography`, `Microsoft Word DOCX`, `embedded`, `glyphs`, `paginated vector PDF`

---

### Scene 11 — Complete System Architecture (Target ~17–20 s)
> Image processing, page மற்றும் word segmentation, TamilCRNN deep learning recognition, CTC decoding, மற்றும் தமிழ் Unicode normalization ஆகியவற்றை இணைப்பதன் மூலம், இந்த முழு workflow உம் கையால் எழுதப்பட்ட தமிழ் ஆவணங்களை editable digital text ஆக மாற்றுகிறது. இது Windows இல் முழுமையாக offline இல் இயங்குகிறது.

**Retained English technical terms:** `Image processing`, `page`, `word segmentation`, `TamilCRNN`, `deep learning recognition`, `CTC decoding`, `Unicode normalization`, `workflow`, `editable digital text`, `Windows`, `offline`

---

### Scene 12 — Closing (Target ~10–13 s)
> Deep learning தொழில்நுட்பம், கையால் எழுதப்பட்ட தமிழ் ஆவணங்களுக்கும் digital text க்கும் இடையிலான இடைவெளியை குறைக்க உதவுகிறது என்பதை எங்கள் project நிரூபிக்கிறது. இதனால் தமிழ் உள்ளடக்கத்தை எளிதாக அணுகவும், edit செய்யவும், பாதுகாக்கவும் முடியும்.

**Retained English technical terms:** `Deep learning`, `digital text`, `project`, `edit`
