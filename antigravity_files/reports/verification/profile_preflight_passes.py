import io, os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

t_import0 = time.time()
from app.main import app
print(f"app.main import: {time.time() - t_import0:.3f}s", flush=True)

app.config['TESTING'] = True
c = app.test_client()

t0 = time.time()
r = c.get('/api/health')
print(f"GET /api/health: {time.time() - t0:.3f}s status={r.status_code}", flush=True)

sdir = os.path.join(ROOT, 'outputs', 'verification', 'sample_testing_after_pdf_change')
for pass_no in (1, 2):
    print(f"\n--- Pass {pass_no} ---", flush=True)
    for s in range(1, 9):
        ext = 'jpeg' if s == 8 else 'jpg'
        p = os.path.join(sdir, f'sample_{s}', f'sample_{s}.{ext}')
        with open(p, 'rb') as f:
            b = f.read()
        t0 = time.time()
        r = c.post('/api/ocr/preflight', data={'image': (io.BytesIO(b), f'sample_{s}.{ext}')})
        dt = time.time() - t0
        q = r.get_json().get('quality_status')
        print(f"  sample_{s}: {dt:.3f}s status={r.status_code} q={q}", flush=True)
