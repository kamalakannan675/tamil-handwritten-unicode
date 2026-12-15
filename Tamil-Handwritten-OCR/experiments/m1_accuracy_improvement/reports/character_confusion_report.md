# Tamil Character & Grapheme Confusion Report

- **Model:** `checkpoints/crnn/best_model_finetuned_inference_only.pt`

## 1. Top Character-Level Confusions Across Held-Out Pages 1–4
| Reference Char | Predicted Char | Count | Classification Hypothesis |
|---|---|---:|---|
| `ு` | `<DEL>` | 12 | Handwriting stroke / CRNN CTC ambiguity |
| `அ` | `வ` | 10 | Handwriting stroke / CRNN CTC ambiguity |
| `ம` | `<DEL>` | 8 | Handwriting stroke / CRNN CTC ambiguity |
| `்` | `<DEL>` | 8 | Handwriting stroke / CRNN CTC ambiguity |
| `க` | `<DEL>` | 7 | Handwriting stroke / CRNN CTC ambiguity |
| `ை` | `<DEL>` | 6 | Handwriting stroke / CRNN CTC ambiguity |
| `த` | `<DEL>` | 5 | Handwriting stroke / CRNN CTC ambiguity |
| `<INS>` | `்` | 5 | Handwriting stroke / CRNN CTC ambiguity |
| `ி` | `<DEL>` | 4 | Handwriting stroke / CRNN CTC ambiguity |
| `உ` | `<DEL>` | 4 | Handwriting stroke / CRNN CTC ambiguity |
| `த` | `க` | 4 | Handwriting stroke / CRNN CTC ambiguity |
| `ப` | `<DEL>` | 3 | Handwriting stroke / CRNN CTC ambiguity |
| `ச` | `<DEL>` | 3 | Handwriting stroke / CRNN CTC ambiguity |
| `ொ` | `<DEL>` | 3 | Handwriting stroke / CRNN CTC ambiguity |
| `ே` | `<DEL>` | 3 | Handwriting stroke / CRNN CTC ambiguity |
| `ண` | `ன` | 3 | Handwriting stroke / CRNN CTC ambiguity |
| `<INS>` | `ழ` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `<INS>` | `ை` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `ச` | `க` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `ர` | `<DEL>` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `ூ` | `<DEL>` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `ற` | `<DEL>` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `ன` | `<DEL>` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `<INS>` | `ி` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `ப` | `ழ` | 2 | Handwriting stroke / CRNN CTC ambiguity |
| `த` | `ழ` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `வ` | `<DEL>` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ம` | `ப` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `<INS>` | `ம` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ை` | `்` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ன` | `ள` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ஆ` | `வ` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `உ` | `வ` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ெ` | `<DEL>` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ய` | `ம` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ள` | `<DEL>` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `<INS>` | `ச` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ட` | `<DEL>` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ு` | `எ` | 1 | Handwriting stroke / CRNN CTC ambiguity |
| `ம` | `ன` | 1 | Handwriting stroke / CRNN CTC ambiguity |

## 2. IIIT-INDIC-HW Validation Word Crops (10 Local Reference Samples)
- **Exact Word Match:** `8/10` | **CER:** `3.00%` (3/100)

| File | Ground Truth | Production M1 Prediction | Base Epoch-21 Prediction | Exact (Prod) | Char Edits (Prod) |
|---|---|---|---|---|---:|
| `val_incorrect_0_val_1.jpg` | `ஆச்சரியமாய்ச்` | `அச்சரியமாய்க்` | `அச்சரியமாய்க்` | `False` | 2/13 |
| `val_incorrect_1_val_2.jpg` | `கூட்டுகிறார்` | `கூட்டுகிறார்` | `கூட்டுகிறார்` | `True` | 0/12 |
| `val_correct_2_val_3.jpg` | `இஞ்சினியரிங்` | `இஞ்சினியரிங்` | `இஞ்சினியரிங்` | `True` | 0/12 |
| `val_incorrect_3_val_4.jpg` | `யூனியன்` | `யூனியன்` | `ஒூனியன்` | `True` | 0/7 |
| `val_incorrect_4_val_5.jpg` | `வரப்போக` | `வரப்போகு` | `வரப்போக` | `False` | 1/7 |
| `val_incorrect_5_val_6.jpg` | `தேடலுக்கு` | `தேடலுக்கு` | `தேடலுக்கு` | `True` | 0/9 |
| `val_correct_6_val_7.jpg` | `காய்ந்த` | `காய்ந்த` | `காய்ந்த` | `True` | 0/7 |
| `val_correct_7_val_8.jpg` | `நுழைகிறார்கள்` | `நுழைகிறார்கள்` | `நுழைகிறார்கள்` | `True` | 0/13 |
| `val_correct_9_val_10.jpg` | `அறிந்ததுமில்லை` | `அறிந்ததுமில்லை` | `அறிந்ததுமில்லை` | `True` | 0/14 |
| `val_correct_10_val_11.jpg` | `குண்டை` | `குண்டை` | `குண்டை` | `True` | 0/6 |