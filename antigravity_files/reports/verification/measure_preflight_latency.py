import os
import sys
import io
import time
import json
import h5py

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# 1. Verify isolated uTHCD HDF5 files are readable
uthcd_dir = os.path.join(ROOT, 'isolated_files', 'datasets', 'data_uthcd')
hdf5_report = {}
for fn in sorted(os.listdir(uthcd_dir)):
    if not fn.endswith('.h5'):
        continue
    fp = os.path.join(uthcd_dir, fn)
    with h5py.File(fp, 'r') as f:
        keys = list(f.keys())
        shapes = {k: {sk: list(f[k][sk].shape) for sk in f[k].keys()} for k in keys}
    hdf5_report[fn] = {'size_bytes': os.path.getsize(fp), 'groups': shapes, 'readable': True}

print("=== ISOLATED HDF5 READABILITY ===", flush=True)
print(json.dumps(hdf5_report, indent=2), flush=True)

# 2. Measure cold vs warm preflight HTTP endpoint latency
from app.main import app
app.config['TESTING'] = True
client = app.test_client()

sample_dir = os.path.join(ROOT, 'outputs', 'verification', 'sample_testing_after_pdf_change')

# Load sample 1..8 bytes first so disk I/O isn't mixed with request timing
samples = {}
for s in range(1, 9):
    ext = 'jpeg' if s == 8 else 'jpg'
    p = os.path.join(sample_dir, f'sample_{s}', f'sample_{s}.{ext}')
    with open(p, 'rb') as f:
        samples[s] = (f'sample_{s}.{ext}', f.read())

print("\n=== COLD START (FIRST CALL TO /api/ocr/preflight) ===", flush=True)
t0 = time.time()
res_cold = client.post('/api/ocr/preflight', data={'image': (io.BytesIO(samples[1][1]), samples[1][0])})
dt_cold = time.time() - t0
print(f"Cold Sample 1: status={res_cold.status_code}, success={res_cold.get_json().get('success')}, elapsed={dt_cold:.3f}s", flush=True)

print("\n=== WARM CALLS (ALL 8 SAMPLES AFTER ENGINE INIT) ===", flush=True)
warm_times = {}
for s in range(1, 9):
    fname, b = samples[s]
    t0 = time.time()
    res = client.post('/api/ocr/preflight', data={'image': (io.BytesIO(b), fname)})
    dt = time.time() - t0
    warm_times[f'sample_{s}'] = {
        'status': res.status_code,
        'success': res.get_json().get('success'),
        'elapsed_sec': round(dt, 4),
    }
    print(f"Warm Sample {s}: status={res.status_code}, success={res.get_json().get('success')}, elapsed={dt:.3f}s", flush=True)

out = {
    'isolated_hdf5': hdf5_report,
    'cold_preflight_sample_1_sec': round(dt_cold, 4),
    'warm_preflight_samples': warm_times,
}
with open(os.path.join(ROOT, 'antigravity_files', 'reports', 'verification', 'preflight_and_hdf5_measurements.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
print("\nSaved measurements JSON cleanly.", flush=True)
