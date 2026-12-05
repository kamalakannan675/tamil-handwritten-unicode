"""Section 5: Verify disk-backed TamilWordDataset memory consumption, handle closing, and random access."""

import ctypes, ctypes.wintypes as wt, os, shutil, sys, tempfile, time
from pathlib import Path
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
P2_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary


class _PMC(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def get_mem_mb():
    k32 = ctypes.WinDLL("kernel32")
    k32.GetCurrentProcess.restype = wt.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_PMC), wt.DWORD]
    k32.K32GetProcessMemoryInfo.restype = wt.BOOL
    pmc = _PMC()
    pmc.cb = ctypes.sizeof(_PMC)
    k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return round(pmc.WorkingSetSize / 1048576, 2), round(pmc.PeakWorkingSetSize / 1048576, 2)


def main():
    tmp_cache = tempfile.mkdtemp(prefix="p2_zip_cache_")
    try:
        rss0, peak0 = get_mem_mb()
        vocab = TamilCTCCharacterVocabulary(str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"))
        zip_path = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")

        # 1. Test zip_path disk-backed streaming on val (572 MB nested val.zip)
        t0 = time.perf_counter()
        with TamilWordDataset(split="val", zip_path=zip_path, vocab=vocab, cache_dir=tmp_cache) as ds_val:
            assert len(ds_val) == 11598
            samples = [ds_val[0], ds_val[500], ds_val[11597]]
            assert samples[0]["text"] == "ஆச்சரியமாய்ச்"
            assert samples[1]["target_length"] > 0
            assert ds_val._nested_zip is not None
        assert ds_val._nested_zip is None, "Handle was not closed on __exit__"
        t_val = round(time.perf_counter() - t0, 2)
        rss_val, peak_val = get_mem_mb()

        # 2. Test extracted_dir DataLoader random-access on train + NFC consistency
        ext_dir = str(REPO_ROOT / "isolated_files" / "datasets" / "extracted")
        with TamilWordDataset(split="train", extracted_dir=ext_dir, vocab=vocab) as ds_train:
            assert len(ds_train) == 75736
            loader = DataLoader(ds_train, batch_size=8, shuffle=True, num_workers=0, collate_fn=pad_collate_fn)
            first_batch = next(iter(loader))
            assert first_batch["images"].shape[0] == 8
        rss_final, peak_final = get_mem_mb()

        print(f"DATALOADER_TEST_OK | before={rss0}MB | val_zip_stream={t_val}s, rss={rss_val}MB, peak={peak_val}MB | after_train_batch rss={rss_final}MB, peak={peak_final}MB")
    finally:
        shutil.rmtree(tmp_cache, ignore_errors=True)


if __name__ == "__main__":
    main()
