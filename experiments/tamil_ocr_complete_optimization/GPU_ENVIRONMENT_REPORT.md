# Kaggle Cloud GPU Training Environment Report

- **Source Metadata:** `kaggle_outputs/environment_metadata.json`
- **Cloud Platform:** Kaggle Notebooks (`Linux-6.18.55+-x86_64-with-glibc2.39`)
- **Python Version:** `3.13.16`
- **PyTorch Version:** `2.11.0+cu130` (`torch.cuda.is_available() == True`)
- **CUDA Toolkit Version:** `13.0`
- **NVIDIA GPUs (`2x` DataParallel):** `Tesla T4` x `2` (`14.56 GB` VRAM per GPU / `15,360 MiB`, driver `580.178.04`)
- **Host CPU & Memory:** `4` logical CPU cores, `31.35 GB` System RAM, `19.50 GB` free `/kaggle/working` disk
- **Data Ingestion Optimization:** Preloaded `75,736` train (`~434 img/s`) and `11,598` val (`~447 img/s`) resized grayscale arrays into the `31.35 GB` host RAM via 32 concurrent threads (`--preload_ram --preload_workers 32`), eliminating remote `/kaggle/input` FUSE I/O starvation.
- **Verification Smoke Test:** Forward + backward CUDA AMP pass on `TamilCRNN` (`loss=0.0101`, `peak_vram=319.8 MB`) confirmed real CUDA execution prior to training.
