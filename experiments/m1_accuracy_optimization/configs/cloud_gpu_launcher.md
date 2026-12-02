# Cloud GPU Fine-Tuning Instructions (Phase 5 Blocker & Ready-to-Run Workflow)

## 1. Local Blocker Verification (2026-12-02)

Full fine-tuning of **TamilCRNN M1** (`checkpoints/crnn/best_model.pt`) across `75,736` training word images (`datasets/raw/tamil_word_dataset.zip`) could **not** execute locally on the development host:
- `torch.__version__`: `2.14.0+cpu`
- `torch.cuda.is_available()`: `False` (`0` CUDA devices, no `nvidia-smi`)
- Host CPU/RAM: 4-core Intel64 Pentium-class CPU (`Family 6 Model 165 Stepping 3`), `3.83 GB` total physical RAM (`0.16 GB` free under OS load)
- Measured CPU word inference speed (`val`, `n=500`, `batch_size=32`): `3.05 samples/sec` (`~63 min` per full 11,598-word validation sweep alone; ~6.9+ hours per training epoch even without backward pass overhead)
- Cloud credentials: No `.kaggle/kaggle.json` or `KAGGLE_USERNAME`/`KAGGLE_KEY` present in environment.

## 2. How to Execute `finetune_m1.py` on a Cloud GPU (Kaggle / Colab / RunPod)

1. Push/pull branch `experiment/m1-accuracy-optimization` with Git LFS (`git lfs pull`) and verify `checkpoints/crnn/best_model.pt` SHA-256 (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`).
2. Extract `datasets/raw/tamil_word_dataset.zip` to fast local SSD/NVMe storage on the GPU instance (e.g., `/kaggle/working/extracted_m1/`):
   ```bash
   mkdir -p /kaggle/working/extracted_m1
   unzip -q datasets/raw/tamil_word_dataset.zip -d /kaggle/working/extracted_m1
   unzip -q /kaggle/working/extracted_m1/train.zip -d /kaggle/working/extracted_m1/train
   unzip -q /kaggle/working/extracted_m1/val.zip -d /kaggle/working/extracted_m1/val
   ```
3. Run verified dry-run sanity check first, then launch GPU fine-tuning:
   ```bash
   python experiments/m1_accuracy_optimization/scripts/finetune_m1.py --dry_run
   python experiments/m1_accuracy_optimization/scripts/finetune_m1.py \
     --config experiments/m1_accuracy_optimization/configs/finetune_config.json \
     --extracted_dir /kaggle/working/extracted_m1 \
     --output_dir experiments/m1_accuracy_optimization/checkpoints/finetuned_candidate
   ```
4. Evaluate the saved `best_model_finetuned.pt` on both the **full 11,598-word validation split**, **16,184-word test split**, and `eval_full_page_benchmark.py` before considering promotion to `main`.
