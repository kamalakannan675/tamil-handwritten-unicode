"""
Builds:
1. Minimal Kaggle checkpoint + source upload bundle:
   experiments/tamil_ocr_complete_optimization/kaggle_bundle/m1-ocr-checkpoint-bundle.zip (~20 MB)
   + bundle_manifest.json (verified SHA-256 of included files).
2. Complete top-to-bottom executable Kaggle GPU fine-tuning notebook:
   experiments/tamil_ocr_complete_optimization/notebooks/Tamil_Handwritten_OCR_M1_Fine_Tuning.ipynb
"""

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]

EXPECTED_M1_SIZE = 17421557
EXPECTED_M1_SHA256 = "CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB"
EXPECTED_DS_SIZE = 5121780332
EXPECTED_DS_SHA256 = "F40CD5286F65A0DC5E8726D9EA06D9F27C577A3C71F21FBCDA2CE277EF2AA269"

BUNDLE_FILES = [
    "checkpoints/crnn/best_model.pt",
    "reports/tamil_ctc_char_vocab.json",
    "experiments/m1_cloud_finetuning_phase2/TRAINING_CONFIGURATION.json",
    "experiments/m1_accuracy_optimization/configs/finetune_config.json",
    "experiments/m1_accuracy_optimization/scripts/finetune_m1.py",
    "experiments/m1_accuracy_optimization/full_page_benchmark/benchmark_manifest.json",
    "src/__init__.py",
    "src/data/__init__.py",
    "src/data/vocab.py",
    "src/data/dataset.py",
    "src/models/__init__.py",
    "src/models/crnn.py",
    "src/inference/__init__.py",
    "src/inference/ctc_decoder.py",
    "src/ocr/__init__.py",
    "src/ocr/page_segmentation.py",
    "src/ocr/full_page_ocr.py",
    "outputs/verification/sample_testing_after_pdf_change/sample_1/sample_1.jpg",
    "outputs/verification/sample_testing_after_pdf_change/sample_2/sample_2.jpg",
    "outputs/verification/sample_testing_after_pdf_change/sample_3/sample_3.jpg",
    "outputs/verification/sample_testing_after_pdf_change/sample_5/sample_5.jpg",
    "outputs/verification/sample_testing_after_pdf_change/sample_6/sample_6.jpg",
    "outputs/verification/hand-written.png",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(4 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest().upper()


def build_checkpoint_bundle() -> Path:
    ckpt_p = REPO_ROOT / "checkpoints/crnn/best_model.pt"
    actual_size = ckpt_p.stat().st_size
    actual_sha = sha256_file(ckpt_p)
    assert actual_size == EXPECTED_M1_SIZE, f"M1 size mismatch: {actual_size}"
    assert actual_sha == EXPECTED_M1_SHA256, f"M1 SHA256 mismatch: {actual_sha}"

    bundle_dir = OPT_ROOT / "kaggle_bundle"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    zip_out = bundle_dir / "m1-ocr-checkpoint-bundle.zip"
    staging = bundle_dir / "files_for_upload"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    manifest_entries = []
    with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in BUNDLE_FILES:
            src_p = REPO_ROOT / rel
            if not src_p.exists():
                raise FileNotFoundError(f"Required bundle file missing: {src_p}")
            zf.write(src_p, arcname=rel)
            dst_p = staging / rel
            dst_p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_p, dst_p)
            manifest_entries.append({
                "path": rel,
                "size_bytes": src_p.stat().st_size,
                "sha256": sha256_file(src_p),
            })

    manifest = {
        "bundle_zip": "experiments/tamil_ocr_complete_optimization/kaggle_bundle/m1-ocr-checkpoint-bundle.zip",
        "bundle_zip_size_bytes": zip_out.stat().st_size,
        "bundle_zip_sha256": sha256_file(zip_out),
        "recommended_kaggle_dataset_slug": "m1-tamil-ocr-checkpoint-bundle",
        "m1_checkpoint_sha256": actual_sha,
        "files_included": manifest_entries,
    }
    (bundle_dir / "bundle_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"BUNDLE_OK: {zip_out.name} ({zip_out.stat().st_size / (1024*1024):.2f} MB), SHA256={manifest['bundle_zip_sha256']}")
    return zip_out


def md_cell(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [ln + "\n" for ln in text.strip("\n").splitlines()],
    }


def code_cell(code: str) -> dict:
    lines = code.strip("\n").splitlines()
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [ln + ("\n" if i < len(lines) - 1 else "") for i, ln in enumerate(lines)],
    }


def build_notebook() -> Path:
    finetune_latest_src = (REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "scripts" / "finetune_m1.py").read_text(encoding="utf-8")
    finetune_latest_b64 = __import__("base64").b64encode(finetune_latest_src.encode("utf-8")).decode("ascii")
    cells = [
        md_cell("""
# Tamil Handwritten OCR — Autonomous Kaggle GPU Fine-Tuning & Evaluation (`TamilCRNN` M1)

This self-contained notebook executes end-to-end resumable GPU fine-tuning of **TamilCRNN M1** and paired evaluation against the locked production baseline:
- **Verified Production Baseline:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, kept immutable)
- **Full Dataset (`103,518` word crops):** `tamil_word_dataset.zip` (`75,736` train / `11,598` val / `16,184` test, SHA-256 `F40CD5286F65A0DC5E8726D9EA06D9F27C577A3C71F21FBCDA2CE277EF2AA269`)
- **Validation-Only Selection:** Held-out `test` (`16,184`) and Population A/B full-page benchmarks are evaluated ONLY after training completes.
- **Resumable Outputs (`/kaggle/working/m1_finetuning_outputs/`):** `best_model_finetuned.pt`, `last_checkpoint.pt`, `final_checkpoint.pt`, `training_log.csv`, `training_configuration.json`, `environment_metadata.json`, `checkpoint_hashes.json`, `validation_metrics.json`, `README.md`, and downloadable `m1_finetuning_results_package.zip`.
"""),
        code_cell("""
# [Step 1 & 2] Environment & Strict CUDA GPU Verification
import json, os, platform, shutil, subprocess, sys
from pathlib import Path
import psutil
import torch

print("Python:", sys.version.split()[0])
print("OS:", platform.platform())
print("PyTorch:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())
print("CPU cores (logical):", os.cpu_count())
print(f"System RAM: {psutil.virtual_memory().total / (1024**3):.2f} GB")
disk_free_gb = shutil.disk_usage("/kaggle/working" if os.path.exists("/kaggle/working") else ".").free / (1024**3)
print(f"Working disk free: {disk_free_gb:.2f} GB")

assert torch.cuda.is_available(), (
    "CUDA GPU NOT DETECTED! In Kaggle Notebook right sidebar -> Session options -> "
    "Accelerator -> select GPU T4 x2 or GPU P100, then re-run this notebook."
)

props = torch.cuda.get_device_properties(0)
gpu_info = {
    "gpu_name": torch.cuda.get_device_name(0),
    "vram_gb": round(props.total_memory / (1024**3), 2),
    "cuda_version": torch.version.cuda,
    "torch_version": torch.__version__,
    "python_version": platform.python_version(),
    "cpu_count": os.cpu_count(),
    "ram_gb": round(psutil.virtual_memory().total / (1024**3), 2),
    "disk_free_gb": round(disk_free_gb, 2),
}
try:
    nvsmi = subprocess.check_output(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"], text=True).strip()
    gpu_info["nvidia_smi"] = nvsmi
    print("nvidia-smi:", nvsmi)
except Exception as e:
    print("nvidia-smi query note:", e)

print("VERIFIED GPU:", json.dumps(gpu_info, indent=2))
"""),
        code_cell("""
# [Step 3, 4, 5 & 6] Dataset & Checkpoint Discovery + Integrity Verification
import hashlib, zipfile

EXPECTED_DS_SIZE = 5121780332
EXPECTED_DS_SHA256 = "F40CD5286F65A0DC5E8726D9EA06D9F27C577A3C71F21FBCDA2CE277EF2AA269"
EXPECTED_M1_SIZE = 17421557
EXPECTED_M1_SHA256 = "CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB"

def sha256_fast(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest().upper()

INPUT_ROOT = Path("/kaggle/input")
WORK_ROOT = Path("/kaggle/working/m1_workspace")
OUT_DIR = Path("/kaggle/working/m1_finetuning_outputs")
WORK_ROOT.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 1. Discover checkpoint bundle or standalone best_model.pt under /kaggle/input
found_ckpt = None
found_bundle_zip = None
found_ds_zip = None
found_extracted_dir = None

for p in INPUT_ROOT.rglob("*"):
    name_l = p.name.lower()
    if name_l == "best_model.pt" and p.is_file() and p.stat().st_size == EXPECTED_M1_SIZE:
        found_ckpt = p
    elif name_l == "m1-ocr-checkpoint-bundle.zip" and p.is_file():
        found_bundle_zip = p
    elif name_l == "tamil_word_dataset.zip" and p.is_file():
        found_ds_zip = p
    elif name_l == "train.txt" and p.is_file() and (p.parent / "vocab.txt").exists() and (p.parent / "val.txt").exists():
        found_extracted_dir = p.parent

# Optional: Prepare project workspace from bundle zip (or clone GitHub experiment branch)
if found_bundle_zip is not None:
    print("Extracting checkpoint & source bundle from:", found_bundle_zip)
    with zipfile.ZipFile(found_bundle_zip, "r") as zf:
        zf.extractall(WORK_ROOT)
elif (INPUT_ROOT).exists():
    # Check if user uploaded unpacked bundle folder directly as Kaggle dataset
    for ck in INPUT_ROOT.rglob("checkpoints/crnn/best_model.pt"):
        bundle_parent = ck.parents[2]
        if (bundle_parent / "src" / "models" / "crnn.py").exists():
            print("Copying unpacked bundle directory from:", bundle_parent)
            shutil.copytree(bundle_parent, WORK_ROOT, dirs_exist_ok=True)
            break

if not (WORK_ROOT / "src" / "models" / "crnn.py").exists():
    print("Bundle source not found in /kaggle/input; attempting git clone of experiment branch...")
    subprocess.run([
        "git", "clone", "--depth", "1", "--branch", "experiment/tamil-ocr-complete-optimization",
        "https://github.com/kamalakannan675/tamil-handwritten-unicode.git", str(WORK_ROOT)
    ], check=True)

BASE_CKPT_PATH = WORK_ROOT / "checkpoints" / "crnn" / "best_model.pt"
if not BASE_CKPT_PATH.exists() and found_ckpt is not None:
    BASE_CKPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(found_ckpt, BASE_CKPT_PATH)

assert BASE_CKPT_PATH.exists(), (
    "Original checkpoints/crnn/best_model.pt not found! Upload m1-ocr-checkpoint-bundle.zip "
    "as a private Kaggle Dataset and attach it via '+ Add Input'."
)
m1_size = BASE_CKPT_PATH.stat().st_size
m1_sha = sha256_fast(BASE_CKPT_PATH)
assert m1_size == EXPECTED_M1_SIZE and m1_sha == EXPECTED_M1_SHA256, f"M1 mismatch: size={m1_size}, sha={m1_sha}"
print(f"[VERIFIED] Base M1 checkpoint: {BASE_CKPT_PATH} ({m1_size} bytes, SHA-256={m1_sha})")

# Auto-upgrade WORK_ROOT finetune_m1.py in-place so existing Kaggle bundle runs 2x GPU DataParallel + fast DataLoader without re-upload
import base64
_ft_target = WORK_ROOT / "experiments" / "m1_accuracy_optimization" / "scripts" / "finetune_m1.py"
_ft_target.parent.mkdir(parents=True, exist_ok=True)
_ft_target.write_bytes(base64.b64decode("__FINETUNE_M1_B64__"))
print("[SYNCED] Upgraded finetune_m1.py with DataParallel (2x T4) + pin_memory + live logging.")

# Verify & stage dataset onto fast local /kaggle/working/extracted_m1 SSD (eliminates slow remote /kaggle/input seeks!)
import time as _time
from concurrent.futures import ThreadPoolExecutor

DS_ZIP_ARG = None
EXTRACTED_DIR_ARG = None
EXTRACT_TARGET = Path("/kaggle/working/extracted_m1")

def stage_folder_to_ssd(src_root: Path, dst_root: Path):
    if (dst_root / ".staged_ok").exists() and (dst_root / "test.txt").exists():
        print("[CACHED] Local SSD dataset already staged at:", dst_root)
        return str(dst_root)
    t_s = _time.time()
    dst_root.mkdir(parents=True, exist_ok=True)
    for fn in ["vocab.txt", "train.txt", "val.txt", "test.txt"]:
        sp = src_root / fn
        if sp.exists():
            shutil.copy2(sp, dst_root / fn)
    for sp_name in ["train", "val", "test"]:
        sp_zip = src_root / f"{sp_name}.zip"
        sp_dir = src_root / sp_name
        out_sp = dst_root / sp_name
        if sp_zip.exists() and not out_sp.exists():
            print(f"  Unpacking {sp_zip.name} to fast local SSD...")
            with zipfile.ZipFile(sp_zip, "r") as zsp:
                zsp.extractall(out_sp)
        elif sp_dir.exists() and not out_sp.exists():
            print(f"  Staging {sp_dir} -> {out_sp} via fast tar/parallel copy...")
            tar_res = subprocess.run(
                f'tar -C "{src_root}" -cf - "{sp_name}" | tar -C "{dst_root}" -xf -',
                shell=True,
            )
            if tar_res.returncode != 0:
                shutil.copytree(sp_dir, out_sp, dirs_exist_ok=True)
    (dst_root / ".staged_ok").write_text("ok", encoding="utf-8")
    print(f"[STAGED] Local SSD dataset ready in {_time.time() - t_s:.1f}s -> {dst_root}")
    return str(dst_root)

if found_ds_zip is not None:
    ds_size = found_ds_zip.stat().st_size
    print(f"Verifying dataset SHA-256 on {found_ds_zip} ({ds_size} bytes)...")
    ds_sha = sha256_fast(found_ds_zip)
    assert ds_size == EXPECTED_DS_SIZE and ds_sha == EXPECTED_DS_SHA256, f"Dataset mismatch: size={ds_size}, sha={ds_sha}"
    print(f"[VERIFIED] Dataset ZIP SHA-256={ds_sha}")
    if disk_free_gb >= 12.0:
        if not (EXTRACT_TARGET / ".staged_ok").exists():
            EXTRACT_TARGET.mkdir(parents=True, exist_ok=True)
            print("Extracting outer + nested split ZIPs to /kaggle/working/extracted_m1...")
            with zipfile.ZipFile(found_ds_zip, "r") as zouter:
                for member in ["vocab.txt", "train.txt", "val.txt", "test.txt", "train.zip", "val.zip", "test.zip"]:
                    if member in zouter.namelist():
                        zouter.extract(member, EXTRACT_TARGET)
            for sp in ["train", "val", "test"]:
                sp_zip = EXTRACT_TARGET / f"{sp}.zip"
                sp_dir = EXTRACT_TARGET / sp
                if sp_zip.exists() and not sp_dir.exists():
                    with zipfile.ZipFile(sp_zip, "r") as zsp:
                        zsp.extractall(sp_dir)
                    sp_zip.unlink()
            (EXTRACT_TARGET / ".staged_ok").write_text("ok", encoding="utf-8")
        EXTRACTED_DIR_ARG = str(EXTRACT_TARGET)
        print("[READY] Using fast SSD directory:", EXTRACTED_DIR_ARG)
    else:
        DS_ZIP_ARG = str(found_ds_zip)
        print("[READY] Using disk-backed ZIP streaming:", DS_ZIP_ARG)
elif found_extracted_dir is not None:
    if disk_free_gb >= 12.0:
        EXTRACTED_DIR_ARG = stage_folder_to_ssd(found_extracted_dir, EXTRACT_TARGET)
    else:
        EXTRACTED_DIR_ARG = str(found_extracted_dir)
        print("[READY] Using attached extracted dataset folder:", EXTRACTED_DIR_ARG)
else:
    raise FileNotFoundError(
        "Dataset not found under /kaggle/input! Attach your uploaded Tamil word dataset containing "
        "tamil_word_dataset.zip (or extracted train/val/test folders) via '+ Add Input'."
    )

os.chdir(WORK_ROOT)
sys.path.insert(0, str(WORK_ROOT))
print("Workspace active:", os.getcwd())
"""),
        code_cell("""
# [Step 7 & 8] Package Verification (no forced torch reinstall)
for mod in ["PIL", "numpy", "torch", "torchvision"]:
    try:
        m = __import__(mod)
        print(f"  OK {mod}: {getattr(m, '__version__', 'installed')}")
    except ImportError:
        print(f"  Installing missing {mod}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", mod])
"""),
        code_cell("""
# [Step 9, 10 & 11] Model, Vocabulary & DataLoader Validation
import unicodedata
from torch.utils.data import DataLoader
from src.data.vocab import TamilCTCCharacterVocabulary
from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.models.crnn import TamilCRNN

vocab = TamilCTCCharacterVocabulary(str(WORK_ROOT / "reports" / "tamil_ctc_char_vocab.json"))
assert len(vocab) == 73 and vocab.blank_id == 0, f"Unexpected vocab: {len(vocab)}, blank={vocab.blank_id}"

ckpt = torch.load(BASE_CKPT_PATH, map_location="cuda")
model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=ckpt.get("hidden_size", 256)).cuda()
model.load_state_dict(ckpt["model_state_dict"])
n_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
print(f"TamilCRNN loaded on CUDA | classes={len(vocab)} | hidden={ckpt.get('hidden_size', 256)} | params={n_params}")
assert n_params == 4350153, f"Parameter count mismatch: {n_params}"

ds_kwargs = {"zip_path": DS_ZIP_ARG, "extracted_dir": EXTRACTED_DIR_ARG, "vocab": vocab, "normalize_unicode": True}
with TamilWordDataset(split="train", **ds_kwargs) as tr, \
     TamilWordDataset(split="val", **ds_kwargs) as va, \
     TamilWordDataset(split="test", **ds_kwargs) as te:
    print(f"Split sizes -> train: {len(tr)} | val: {len(va)} | test: {len(te)} | total: {len(tr)+len(va)+len(te)}")
    assert (len(tr), len(va), len(te)) == (75736, 11598, 16184), "Unexpected split counts!"
    # Check NFC roundtrip & sample tensor loading
    raw_words = tr.word_lexicon
    nfc_words = sorted({unicodedata.normalize("NFC", w) for w in raw_words})
    mismatches = sum(1 for w in nfc_words if vocab.decode(vocab.encode(w)) != w)
    print(f"Vocab NFC audit: {len(raw_words)} raw -> {len(nfc_words)} unique NFC words | roundtrip mismatches: {mismatches}")
    assert mismatches == 0
    s0 = va[0]
    assert s0["text"] == unicodedata.normalize("NFC", s0["text"])
    print("Sample val[0] loaded OK:", s0["text"], s0["image"].shape)
"""),
        code_cell("""
# [Step 12] CUDA Forward / Backward Smoke Test & VRAM Measurement
import torch.nn as nn

torch.cuda.reset_peak_memory_stats()
batch_ds = TamilWordDataset(split="train", zip_path=DS_ZIP_ARG, extracted_dir=EXTRACTED_DIR_ARG, vocab=vocab, normalize_unicode=True, max_samples=16)
loader = DataLoader(batch_ds, batch_size=8, collate_fn=pad_collate_fn)
b = next(iter(loader))
batch_ds.close()

opt = torch.optim.AdamW(model.parameters(), lr=2e-5, weight_decay=1e-4)
crit = nn.CTCLoss(blank=0, zero_infinity=True)
model.train()
with torch.amp.autocast("cuda", enabled=True):
    logits = model(b["images"].cuda())
    loss = crit(logits.log_softmax(2), b["targets"].cuda(), b["input_lengths"].cuda(), b["target_lengths"].cuda())
loss.backward()
opt.zero_grad(set_to_none=True)  # Smoke test only; do not step on smoke batch
peak_vram_mb = torch.cuda.max_memory_allocated() / (1024**2)
print(f"CUDA SMOKE TEST OK | loss={loss.item():.4f} | peak_vram={peak_vram_mb:.1f} MB")
del model, ckpt
torch.cuda.empty_cache()
"""),
        code_cell("""
# [Step 13, 14, 15 & 16] Full Resumable Multi-GPU Fine-Tuning (live streaming logs)
cfg_path = WORK_ROOT / "experiments" / "m1_accuracy_optimization" / "configs" / "finetune_config.json"
cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
n_gpus = torch.cuda.device_count()
eff_bs = 256 if n_gpus >= 2 else 128
eff_lr = 4e-5 if eff_bs >= 256 else 3e-5
eff_workers = min(4, os.cpu_count() or 2)
eff_epochs = 15
eff_patience = 4

cfg_eff = {**cfg, "batch_size": eff_bs, "learning_rate": eff_lr, "num_workers": eff_workers, "max_epochs": eff_epochs, "early_stopping_patience": eff_patience, "gpu_count": n_gpus}
print("Launching full-capacity GPU fine-tuning with effective settings:", json.dumps({k: cfg_eff[k] for k in ["batch_size", "learning_rate", "num_workers", "max_epochs", "early_stopping_patience", "gpu_count"]}, indent=2))

cmd = [
    sys.executable, "-u",
    str(WORK_ROOT / "experiments" / "m1_accuracy_optimization" / "scripts" / "finetune_m1.py"),
    "--config", str(cfg_path),
    "--output_dir", str(OUT_DIR),
    "--batch_size", str(eff_bs),
    "--lr", str(eff_lr),
    "--num_workers", str(eff_workers),
    "--max_epochs", str(eff_epochs),
    "--patience", str(eff_patience),
    "--log_interval", "50",
]
if EXTRACTED_DIR_ARG:
    cmd.extend(["--extracted_dir", EXTRACTED_DIR_ARG])

last_ckpt = OUT_DIR / "last_checkpoint.pt"
if last_ckpt.exists():
    print("Found existing last_checkpoint.pt — resuming interrupted run!")
    cmd.extend(["--resume", str(last_ckpt)])

proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
for line in proc.stdout:
    print(line, end="", flush=True)
ret = proc.wait()
if ret != 0:
    raise subprocess.CalledProcessError(ret, cmd)

(OUT_DIR / "training_configuration.json").write_text(json.dumps(cfg_eff, indent=2), encoding="utf-8")
(OUT_DIR / "environment_metadata.json").write_text(json.dumps(gpu_info, indent=2), encoding="utf-8")
print("Training completed. Files in OUT_DIR:", [p.name for p in sorted(OUT_DIR.iterdir())])
"""),
        code_cell("""
# [Step 17] Final Paired Evaluation: Full Val (11,598), Full Held-Out Test (16,184) & Full-Page OCR
import time
import pandas as pd
from PIL import Image
from src.data.vocab import repair_geminate_virama
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode, levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence

log_df = pd.read_csv(OUT_DIR / "training_log.csv")
print("=== Training Curve Summary ===")
print(log_df.to_string(index=False))

FINE_CKPT_PATH = OUT_DIR / "best_model_finetuned.pt"
assert FINE_CKPT_PATH.exists(), "best_model_finetuned.pt missing!"

def evaluate_word_split(ckpt_p: Path, split_name: str, batch_size: int = 256):
    c = torch.load(ckpt_p, map_location="cuda")
    m = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=c.get("hidden_size", 256)).cuda()
    m.load_state_dict(c["model_state_dict"])
    m.eval()
    crit = nn.CTCLoss(blank=0, zero_infinity=True)
    with TamilWordDataset(split=split_name, **ds_kwargs) as ds:
        loader = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=min(4, os.cpu_count() or 2), pin_memory=True, collate_fn=pad_collate_fn)
        preds, gts, loss_sum, anoms = [], [], 0.0, 0
        t0 = time.perf_counter()
        with torch.no_grad():
            for b in loader:
                logits = m(b["images"].cuda())
                loss = crit(logits.log_softmax(2), b["targets"].cuda(), b["input_lengths"].cuda(), b["target_lengths"].cuda())
                if torch.isfinite(loss):
                    loss_sum += float(loss.item())
                dec = [unicodedata.normalize("NFC", repair_geminate_virama(x)) for x in ctc_greedy_decode(logits, vocab, blank_idx=0)]
                preds.extend(dec)
                gts.extend(b["texts"])
                anoms += sum(len(validate_tamil_unicode_sequence(x)) for x in dec)
        dt = time.perf_counter() - t0
    return {
        "samples": len(gts),
        "avg_ctc_loss": round(loss_sum / max(1, len(loader)), 6),
        "cer_pct": round(compute_cer(preds, gts) * 100.0, 4),
        "wer_pct": round(compute_wer(preds, gts) * 100.0, 4),
        "exact_match_pct": round(compute_exact_accuracy(preds, gts) * 100.0, 4),
        "unicode_anomalies": anoms,
        "latency_ms_per_word": round(dt * 1000.0 / max(1, len(gts)), 3),
        "total_sec": round(dt, 2),
    }

word_eval = {
    "baseline_m1": {
        "val_full": evaluate_word_split(BASE_CKPT_PATH, "val"),
        "test_full": evaluate_word_split(BASE_CKPT_PATH, "test"),
    },
    "finetuned_m1": {
        "val_full": evaluate_word_split(FINE_CKPT_PATH, "val"),
        "test_full": evaluate_word_split(FINE_CKPT_PATH, "test"),
    },
}
print("=== Full Val & Test Comparison ===")
print(json.dumps(word_eval, indent=2))

# Full-Page OCR comparison (Baseline Seg vs Enhanced Seg on both M1 and Fine-tuned M1)
def eval_full_page_suite(ckpt_p: Path, enhanced_seg: bool):
    ocr = TamilFullPageOCR(checkpoint_path=str(ckpt_p), vocab_path=str(WORK_ROOT / "reports" / "tamil_ctc_char_vocab.json"), device="cuda", enhanced_segmentation=enhanced_seg)
    manifest = json.loads((WORK_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    rows = []
    for item in manifest["samples"]:
        im = Image.open(WORK_ROOT / item["image_path"]).convert("RGB")
        res = ocr.process_document(im, enable_word_refusion=False)
        pred_lines = [unicodedata.normalize("NFC", ln.strip()) for ln in res.get("full_text", "").splitlines() if ln.strip()]
        gt_lines = [unicodedata.normalize("NFC", ln.strip()) for ln in item["ground_truth_lines"] if ln.strip()]
        gt_t, pr_t = "\\n".join(gt_lines), "\\n".join(pred_lines)
        rows.append({
            "sample_id": item["sample_id"],
            "gt_lines": len(gt_lines),
            "pred_lines": len(pred_lines),
            "gt_chars": len(gt_t),
            "char_ed": levenshtein_distance(list(pr_t), list(gt_t)),
            "gt_words": len(gt_t.split()),
            "word_ed": levenshtein_distance(pr_t.split(), gt_t.split()),
            "exact_doc": pr_t == gt_t,
            "anomalies": len(res.get("anomalies", [])),
        })
    pop_a_ids = {"U17_SMP_001", "U17_SMP_002", "U17_SMP_003", "U17_SMP_005", "U17_SMP_006"}
    def agg(sub):
        return {
            "cer_pct": round(sum(r["char_ed"] for r in sub) * 100.0 / max(1, sum(r["gt_chars"] for r in sub)), 2),
            "wer_pct": round(sum(r["word_ed"] for r in sub) * 100.0 / max(1, sum(r["gt_words"] for r in sub)), 2),
            "exact_docs": sum(1 for r in sub if r["exact_doc"]),
            "false_lines": sum(max(0, r["pred_lines"] - r["gt_lines"]) for r in sub),
            "missed_lines": sum(max(0, r["gt_lines"] - r["pred_lines"]) for r in sub),
            "anomalies": sum(r["anomalies"] for r in sub),
        }
    return {"pop_a": agg([r for r in rows if r["sample_id"] in pop_a_ids]), "pop_b": agg(rows)}

full_page_eval = {
    "orig_m1_baseline_seg": eval_full_page_suite(BASE_CKPT_PATH, False),
    "orig_m1_enhanced_seg": eval_full_page_suite(BASE_CKPT_PATH, True),
    "finetuned_m1_enhanced_seg": eval_full_page_suite(FINE_CKPT_PATH, True),
}
print("=== Full-Page OCR Comparison ===")
print(json.dumps(full_page_eval, indent=2))
(OUT_DIR / "validation_metrics.json").write_text(json.dumps({"word_eval": word_eval, "full_page_eval": full_page_eval}, indent=2), encoding="utf-8")
"""),
        code_cell(r"""
# [Step 18 & 19] Final Output Manifest & Downloadable Archive Packaging
readme_txt = (
    "# Kaggle M1 Fine-Tuning Output Package\n"
    f"Base Checkpoint SHA-256: {EXPECTED_M1_SHA256}\n"
    f"GPU: {gpu_info.get('gpu_name')} ({gpu_info.get('vram_gb')} GB VRAM)\n"
)
(OUT_DIR / "README.md").write_text(readme_txt, encoding="utf-8")

PKG_ZIP = Path("/kaggle/working/m1_finetuning_results_package.zip")
with zipfile.ZipFile(PKG_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file():
            zf.write(p, arcname=p.name)

print("EXPORT_READY:", PKG_ZIP, f"({PKG_ZIP.stat().st_size / (1024*1024):.2f} MB)")
print("CHECKPOINT_HASHES:")
print((OUT_DIR / "checkpoint_hashes.json").read_text(encoding="utf-8"))
"""),
    ]

    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.11",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    for c in cells:
        if c["cell_type"] == "code":
            c["source"] = [ln.replace("__FINETUNE_M1_B64__", finetune_latest_b64) for ln in c["source"]]

    nb_dir = OPT_ROOT / "notebooks"
    nb_dir.mkdir(parents=True, exist_ok=True)
    nb_path = nb_dir / "Tamil_Handwritten_OCR_M1_Fine_Tuning.ipynb"
    nb_path.write_text(json.dumps(nb, indent=2, ensure_ascii=False), encoding="utf-8")
    # Validate syntax of every code cell cleanly
    for idx, c in enumerate(cells):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"cell_{idx}.py", "exec")
    print(f"NOTEBOOK_OK: {nb_path} ({len(cells)} cells, all Python cells compiled cleanly)")
    return nb_path


def main():
    build_checkpoint_bundle()
    build_notebook()


if __name__ == "__main__":
    main()
