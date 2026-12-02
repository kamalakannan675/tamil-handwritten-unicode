"""
Reproducible Cloud GPU Fine-Tuning Pipeline for TamilCRNN M1 (Phase 5).

Features:
- Initializes strictly from checkpoints/crnn/best_model.pt without modifying original weights.
- AdamW optimizer (default lr=2e-5, weight_decay=1e-4), ReduceLROnPlateau, grad clip 5.0.
- Automatic CUDA AMP mixed precision when CUDA GPU is present.
- Conservative handwriting augmentation (no semantic flips).
- Never trains on test split; monitors validation CER/WER/Exact Match every epoch.
- Supports --dry_run to validate pipeline wiring on CPU without GPU.
"""

import argparse
import csv
import hashlib
import json
import os
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torchvision.transforms.functional as TF
from PIL import Image
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode
from src.models.crnn import TamilCRNN


class AugmentedWordDataset(TamilWordDataset):
    """Wraps TamilWordDataset with conservative handwriting augmentations on training split."""

    def __init__(self, aug_cfg: dict, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.aug_cfg = aug_cfg

    def __getitem__(self, idx: int):
        sample = super().__getitem__(idx)
        if self.split != "train":
            return sample
        t_img = sample["image"]  # (1, H, W), ink=1.0, bg=0.0
        if random.random() < 0.7:
            angle = random.uniform(-self.aug_cfg["rotation_deg"], self.aug_cfg["rotation_deg"])
            scale = random.uniform(*self.aug_cfg["scale_range"])
            tx = random.uniform(-self.aug_cfg["translate_frac"], self.aug_cfg["translate_frac"]) * t_img.shape[2]
            ty = random.uniform(-self.aug_cfg["translate_frac"], self.aug_cfg["translate_frac"]) * t_img.shape[1]
            t_img = TF.affine(t_img, angle=angle, translate=[int(round(tx)), int(round(ty))], scale=scale, shear=0.0, fill=0.0)
        if random.random() < 0.5:
            gain = 1.0 + random.uniform(-self.aug_cfg["brightness_contrast_jitter"], self.aug_cfg["brightness_contrast_jitter"])
            t_img = torch.clamp(t_img * gain, 0.0, 1.0)
        if random.random() < 0.3:
            noise = torch.randn_like(t_img) * self.aug_cfg["gaussian_noise_std"]
            t_img = torch.clamp(t_img + noise, 0.0, 1.0)
        sample["image"] = t_img
        return sample


def main():
    parser = argparse.ArgumentParser(description="Fine-tune TamilCRNN M1 on Cloud GPU")
    parser.add_argument("--config", type=str, default=str(EXP_ROOT / "configs" / "finetune_config.json"))
    parser.add_argument("--extracted_dir", type=str, default=None, help="Extracted dataset dir if pre-unpacked on cloud disk")
    parser.add_argument("--output_dir", type=str, default=str(EXP_ROOT / "checkpoints" / "finetuned_candidate"))
    parser.add_argument("--resume", type=str, default=None, help="Path to last_checkpoint.pt to resume interrupted training")
    parser.add_argument("--dry_run", action="store_true", help="Verify architecture, optimizer, and config wiring without training")
    args = parser.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    ckpt_path = REPO_ROOT / cfg["base_checkpoint"]
    vocab_path = REPO_ROOT / cfg["vocab_path"]
    base_sha = hashlib.sha256(ckpt_path.read_bytes()).hexdigest().upper()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device} | Base checkpoint SHA-256: {base_sha}")

    if args.dry_run:
        vocab = TamilCTCCharacterVocabulary(str(vocab_path))
        ckpt = torch.load(ckpt_path, map_location="cpu")
        model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=ckpt.get("hidden_size", 256)).to(device)
        model.load_state_dict(ckpt["model_state_dict"])
        opt = torch.optim.AdamW(model.parameters(), lr=cfg["learning_rate"], weight_decay=cfg["weight_decay"])
        sched = torch.optim.lr_scheduler.ReduceLROnPlateau(
            opt, mode=cfg["scheduler"]["mode"], factor=cfg["scheduler"]["factor"], patience=cfg["scheduler"]["patience"]
        )
        x = torch.zeros(2, 1, 64, 128, device=device)
        tgts = torch.tensor([3, 4, 5, 6], dtype=torch.long)
        logits = model(x)
        loss = nn.CTCLoss(blank=0, zero_infinity=True)(logits.log_softmax(2), tgts, torch.tensor([32, 32]), torch.tensor([2, 2]))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), cfg["grad_clip_norm"])
        opt.step()
        sched.step(float(loss.item()))
        print(f"DRY_RUN_OK: 1 synthetic AdamW+scheduler step succeeded (loss={loss.item():.4f}) without altering production checkpoint.")
        return

    if not torch.cuda.is_available():
        raise RuntimeError(
            "Full fine-tuning across 75,736 training images requires a CUDA GPU. "
            "No CUDA GPU detected on this host (torch.cuda.is_available() == False). Pass --dry_run for wiring validation."
        )

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    vocab = TamilCTCCharacterVocabulary(str(vocab_path))
    ckpt = torch.load(ckpt_path, map_location=device)
    hidden_size = ckpt.get("hidden_size", 256)
    model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=hidden_size).to(device)
    model.load_state_dict(ckpt["model_state_dict"])

    env_meta = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "torch": torch.__version__,
        "cuda_version": torch.version.cuda,
        "gpu_name": torch.cuda.get_device_name(0),
        "gpu_vram_gb": round(torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2),
        "base_checkpoint_sha256": base_sha,
    }
    (out_dir / "environment_metadata.json").write_text(json.dumps(env_meta, indent=2), encoding="utf-8")
    (out_dir / "training_config_snapshot.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    zip_arg = None if args.extracted_dir else str(REPO_ROOT / cfg["dataset_zip_path"])
    train_ds = AugmentedWordDataset(cfg["augmentation"], split="train", zip_path=zip_arg, extracted_dir=args.extracted_dir, vocab=vocab, normalize_unicode=True)
    val_ds = TamilWordDataset(split="val", zip_path=zip_arg, extracted_dir=args.extracted_dir, vocab=vocab, normalize_unicode=True)
    train_loader = DataLoader(train_ds, batch_size=cfg["batch_size"], shuffle=True, num_workers=2, collate_fn=pad_collate_fn)
    val_loader = DataLoader(val_ds, batch_size=cfg["batch_size"], shuffle=False, num_workers=2, collate_fn=pad_collate_fn)

    criterion = nn.CTCLoss(blank=0, zero_infinity=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg["learning_rate"], weight_decay=cfg["weight_decay"])
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode=cfg["scheduler"]["mode"], factor=cfg["scheduler"]["factor"], patience=cfg["scheduler"]["patience"]
    )
    use_amp = bool(cfg["mixed_precision"] and torch.cuda.is_available())
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    start_epoch = 1
    best_val_cer = float("inf")
    patience_left = cfg["early_stopping_patience"]
    history = []

    if args.resume and Path(args.resume).exists():
        res_ckpt = torch.load(args.resume, map_location=device)
        model.load_state_dict(res_ckpt["model_state_dict"])
        optimizer.load_state_dict(res_ckpt["optimizer_state_dict"])
        if "scheduler_state_dict" in res_ckpt:
            scheduler.load_state_dict(res_ckpt["scheduler_state_dict"])
        if "scaler_state_dict" in res_ckpt and use_amp:
            scaler.load_state_dict(res_ckpt["scaler_state_dict"])
        start_epoch = int(res_ckpt.get("epoch", 0)) + 1
        best_val_cer = float(res_ckpt.get("best_val_cer", float("inf")))
        patience_left = int(res_ckpt.get("patience_left", cfg["early_stopping_patience"]))
        history = list(res_ckpt.get("history", []))
        print(f"Resumed training from {args.resume} at epoch {start_epoch} (best_val_cer={best_val_cer:.6f})")

    log_csv = out_dir / "training_log.csv"
    try:
        for epoch in range(start_epoch, cfg["max_epochs"] + 1):
            t_ep0 = time.time()
            model.train()
            train_loss_sum = 0.0
            for batch in train_loader:
                optimizer.zero_grad(set_to_none=True)
                imgs = batch["images"].to(device)
                tgts = batch["targets"].to(device)
                inp_l = batch["input_lengths"].to(device)
                tgt_l = batch["target_lengths"].to(device)
                with torch.amp.autocast("cuda", enabled=use_amp):
                    logits = model(imgs)
                    loss = criterion(logits.log_softmax(2), tgts, inp_l, tgt_l)
                scaler.scale(loss).backward()
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), cfg["grad_clip_norm"])
                scaler.step(optimizer)
                scaler.update()
                if torch.isfinite(loss):
                    train_loss_sum += float(loss.item())

            model.eval()
            val_loss_sum, preds, gts = 0.0, [], []
            with torch.no_grad():
                for batch in val_loader:
                    imgs = batch["images"].to(device)
                    logits = model(imgs)
                    loss = criterion(logits.log_softmax(2), batch["targets"].to(device), batch["input_lengths"].to(device), batch["target_lengths"].to(device))
                    if torch.isfinite(loss):
                        val_loss_sum += float(loss.item())
                    preds.extend(ctc_greedy_decode(logits, vocab, blank_idx=0))
                    gts.extend(batch["texts"])

            val_cer = compute_cer(preds, gts)
            val_wer = compute_wer(preds, gts)
            val_acc = compute_exact_accuracy(preds, gts)
            avg_val_loss = val_loss_sum / max(1, len(val_loader))
            scheduler.step(val_cer)
            row = {
                "epoch": epoch,
                "train_loss": train_loss_sum / max(1, len(train_loader)),
                "val_loss": avg_val_loss,
                "val_cer": val_cer,
                "val_wer": val_wer,
                "val_acc": val_acc,
                "lr": optimizer.param_groups[0]["lr"],
                "duration_sec": round(time.time() - t_ep0, 2),
            }
            history.append(row)

            if val_cer < best_val_cer:
                best_val_cer = val_cer
                patience_left = cfg["early_stopping_patience"]
                torch.save({
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "scheduler_state_dict": scheduler.state_dict(),
                    "scaler_state_dict": scaler.state_dict() if use_amp else {},
                    "val_metrics": row,
                    "num_classes": len(vocab),
                    "hidden_size": hidden_size,
                    "vocab_size": len(vocab),
                    "base_checkpoint_sha256": base_sha,
                }, out_dir / "best_model_finetuned.pt")
            else:
                patience_left -= 1

            state_payload = {
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "scheduler_state_dict": scheduler.state_dict(),
                "scaler_state_dict": scaler.state_dict() if use_amp else {},
                "best_val_cer": best_val_cer,
                "patience_left": patience_left,
                "history": history,
                "num_classes": len(vocab),
                "hidden_size": hidden_size,
                "base_checkpoint_sha256": base_sha,
            }
            torch.save(state_payload, out_dir / "last_checkpoint.pt")
            with open(log_csv, "w", newline="", encoding="utf-8") as cf:
                writer = csv.DictWriter(cf, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerows(history)
            (out_dir / "finetune_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")

            if patience_left <= 0:
                break

        torch.save(state_payload, out_dir / "final_checkpoint.pt")
        hashes = {}
        for fn in ["best_model_finetuned.pt", "last_checkpoint.pt", "final_checkpoint.pt"]:
            fp = out_dir / fn
            if fp.exists():
                hashes[fn] = hashlib.sha256(fp.read_bytes()).hexdigest().upper()
        (out_dir / "checkpoint_hashes.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")
    finally:
        train_ds.close()
        val_ds.close()


if __name__ == "__main__":
    main()
