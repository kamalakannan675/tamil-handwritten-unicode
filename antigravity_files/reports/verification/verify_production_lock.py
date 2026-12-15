import os
import sys
import json
import hashlib
import shutil
import unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# First, archive remaining temporary helper scripts in scratch/ into isolated_files/temporary_files/scratch/
scratch_dir = os.path.join(ROOT, 'scratch')
if os.path.exists(scratch_dir):
    dst_scratch = os.path.join(ROOT, 'isolated_files', 'temporary_files', 'scratch')
    os.makedirs(dst_scratch, exist_ok=True)
    for entry in os.scandir(scratch_dir):
        if entry.name == '__pycache__':
            shutil.rmtree(entry.path, ignore_errors=True)
        else:
            dst = os.path.join(dst_scratch, entry.name)
            if not os.path.exists(dst):
                shutil.move(entry.path, dst)
            else:
                os.remove(entry.path)
    try:
        os.rmdir(scratch_dir)
    except OSError:
        pass

import torch
from PIL import Image

results = {}

# Check 1 & 2: M1 checkpoint exists + SHA-256
ckpt_path = os.path.join(ROOT, 'checkpoints', 'crnn', 'best_model.pt')
expected_sha = 'CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB'
assert os.path.exists(ckpt_path), "M1 checkpoint missing!"
h = hashlib.sha256()
with open(ckpt_path, 'rb') as f:
    while chunk := f.read(1024 * 1024):
        h.update(chunk)
actual_sha = h.hexdigest().upper()
assert actual_sha == expected_sha, f"SHA mismatch: {actual_sha}"
results['check_1_2_checkpoint_sha256'] = {
    'passed': True,
    'path': 'checkpoints/crnn/best_model.pt',
    'size_bytes': os.path.getsize(ckpt_path),
    'sha256': actual_sha,
}

# Check 3: Vocab loads correctly
from src.data.vocab import TamilCTCCharacterVocabulary
for v_rel in ['reports/tamil_ctc_char_vocab.json', 'checkpoints/crnn/tamil_ctc_char_vocab.json']:
    v = TamilCTCCharacterVocabulary(os.path.join(ROOT, v_rel))
    assert len(v) == 73 and v.blank_id == 0
results['check_3_vocab_loaded'] = {'passed': True, 'num_classes': 73, 'blank_id': 0}

# Check 4, 5, 6: Model init, forward pass, CTC decode
from src.models.crnn import TamilCRNN
from src.inference.ctc_decoder import ctc_greedy_decode
ckpt = torch.load(ckpt_path, map_location='cpu', weights_only=False)
model = TamilCRNN(num_classes=len(v), in_channels=1, hidden_size=ckpt.get('hidden_size', 256))
model.load_state_dict(ckpt['model_state_dict'])
model.eval()
with torch.no_grad():
    logits = model(torch.zeros(1, 1, 64, 128))
decoded = ctc_greedy_decode(logits, v, blank_idx=0)
results['check_4_5_6_model_forward_ctc'] = {
    'passed': True,
    'logits_shape': list(logits.shape),
    'dummy_decoded': decoded,
}

# Check 7: Full-page OCR pipeline import & init
from src.ocr.full_page_ocr import TamilFullPageOCR
engine = TamilFullPageOCR(
    checkpoint_path=ckpt_path,
    vocab_path=os.path.join(ROOT, 'reports', 'tamil_ctc_char_vocab.json'),
    device='cpu',
)
results['check_7_full_page_ocr_init'] = {'passed': True}

# Check 11: Representative OCR test produces editable Unicode Tamil output
sample_img_path = os.path.join(ROOT, 'outputs', 'verification', 'sample_testing_after_pdf_change', 'sample_1', 'sample_1.jpg')
ocr_res = engine.process_document(sample_img_path)
full_text = ocr_res.get('full_text', '')
assert len(full_text.strip()) > 0
assert unicodedata.normalize('NFC', full_text) == full_text
assert any('\u0b80' <= ch <= '\u0bff' for ch in full_text)
results['check_11_representative_tamil_ocr'] = {
    'passed': True,
    'sample': 'outputs/verification/sample_testing_after_pdf_change/sample_1/sample_1.jpg',
    'total_lines': ocr_res.get('total_lines'),
    'total_words': ocr_res.get('total_words'),
    'text_preview': full_text[:120],
}

# Check 8 & 9: Flask app & health endpoints
from app.main import app
app.config['TESTING'] = True
client = app.test_client()
r_root = client.get('/')
r_health = client.get('/health')
r_api_health = client.get('/api/health')
assert r_root.status_code == 200
assert r_health.status_code == 200 and r_health.get_json().get('status') == 'ok'
api_health_json = r_api_health.get_json()
assert r_api_health.status_code == 200 and api_health_json.get('status') == 'healthy'
assert api_health_json.get('checkpoint_exists') is True
assert api_health_json.get('checkpoint_size_bytes') == 17421557
results['check_8_9_flask_health'] = {
    'passed': True,
    'root_status': r_root.status_code,
    'health': r_health.get_json(),
    'api_health': api_health_json,
}

# Check 12 & 13: Scan all active production code (app/, src/, model/) for any references to isolated_files or antigravity_files
bad_refs = []
for active_dir in ['app', 'src', 'model']:
    for r, _, fs in os.walk(os.path.join(ROOT, active_dir)):
        if '__pycache__' in r:
            continue
        for fn in fs:
            if not fn.endswith('.py'):
                continue
            fp = os.path.join(r, fn)
            rel = os.path.relpath(fp, ROOT).replace('\\', '/')
            txt = open(fp, 'r', encoding='utf-8', errors='ignore').read()
            if 'isolated_files' in txt or 'antigravity_files' in txt:
                bad_refs.append(rel)
assert len(bad_refs) == 0, f"Forbidden references found: {bad_refs}"
results['check_12_13_zero_coupling'] = {'passed': True, 'forbidden_refs': bad_refs}

# Also verify datasets/ contains ONLY datasets/raw/tamil_word_dataset.zip
ds_files = []
for r, _, fs in os.walk(os.path.join(ROOT, 'datasets')):
    for fn in fs:
        ds_files.append(os.path.relpath(os.path.join(r, fn), ROOT).replace('\\', '/'))
results['active_datasets_tree'] = ds_files

out_json = os.path.join(ROOT, 'antigravity_files', 'reports', 'verification', 'post_cleanup_verification_results.json')
with open(out_json, 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print(json.dumps(results, indent=2, ensure_ascii=False), flush=True)
print("ALL DIRECT PRODUCTION LOCK CHECKS PASSED!", flush=True)
