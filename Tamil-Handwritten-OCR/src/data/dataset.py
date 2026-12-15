"""
dataset.py - Memory-Efficient PyTorch Dataset and Collate for Tamil Handwritten Word Recognition.

Supports:
1. Direct lazy access to images from nested ZIPs (e.g. datasets/raw/tamil_word_dataset.zip -> val.zip)
   OR from extracted disk directories (e.g. /kaggle/working/data/extracted/val/1.jpg).
2. Parsing train.txt, val.txt, test.txt mapping: '<rel_image_path>, <vocab_id>'.
3. Resolving vocab_id to authentic Tamil Unicode string using vocab.txt.
4. Aspect-ratio preserving resizing to target_height (default 64) and proportional width scaling.
5. Inverting and normalizing grayscale images to [0.0, 1.0].
6. Variable-width batching with pad_collate_fn ensuring valid CTC sequence lengths.
"""

import os
import io
import shutil
import tempfile
import unicodedata
import zipfile
from typing import List, Tuple, Dict, Optional, Union, Any
import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset

from src.data.vocab import TamilCTCCharacterVocabulary

class TamilWordDataset(Dataset):
    def __init__(self,
                 split: str,
                 zip_path: Optional[str] = None,
                 extracted_dir: Optional[str] = None,
                 vocab: Optional[TamilCTCCharacterVocabulary] = None,
                 vocab_txt_path: Optional[str] = None,
                 target_height: int = 64,
                 max_width: int = 512,
                 max_samples: Optional[int] = None,
                 normalize_unicode: bool = True,
                 cache_dir: Optional[str] = None):
        """
        Args:
            split: 'train', 'val', or 'test'
            zip_path: Path to main zip archive (e.g. datasets/raw/tamil_word_dataset.zip)
            extracted_dir: Path to directory containing extracted split folders (e.g. /kaggle/working/extracted)
            vocab: Pre-loaded TamilCTCCharacterVocabulary instance
            vocab_txt_path: Path to vocab.txt if extracted
            target_height: Fixed image height (default: 64)
            max_width: Maximum image width after aspect-ratio scaling (default: 512)
            max_samples: Optional limit on samples for debugging/smoke testing
            normalize_unicode: Enforce consistent Unicode NFC normalization across splits (default: True)
            cache_dir: Optional disk cache directory for streaming nested split ZIPs without RAM buffering
        """
        self.split = split.lower()
        assert self.split in ['train', 'val', 'test'], f"Invalid split: {split}"
        
        self.zip_path = zip_path
        self.extracted_dir = extracted_dir
        self.target_height = target_height
        self.max_width = max_width
        self.normalize_unicode = normalize_unicode
        self.cache_dir = cache_dir or os.path.join(tempfile.gettempdir(), "tamil_ocr_zip_cache")
        
        # Load Vocabulary
        if vocab is not None:
            self.vocab = vocab
        elif vocab_txt_path and os.path.exists(vocab_txt_path):
            with open(vocab_txt_path, 'r', encoding='utf-8') as f:
                words = f.read().splitlines()
            self.vocab = TamilCTCCharacterVocabulary()
            self.vocab.build_from_words(words)
        elif self.zip_path and os.path.exists(self.zip_path):
            with zipfile.ZipFile(self.zip_path, 'r') as z:
                with z.open('vocab.txt') as f:
                    words = f.read().decode('utf-8').splitlines()
            self.vocab = TamilCTCCharacterVocabulary()
            self.vocab.build_from_words(words)
        else:
            raise ValueError("Either vocab, vocab_txt_path, or valid zip_path must be provided.")
            
        # Load Word Lexicon (the full word list that maps vocab_id -> Tamil word string)
        # Priority: explicit vocab_txt_path -> extracted_dir/vocab.txt -> nested zip
        self.word_lexicon: List[str] = []
        if vocab_txt_path and os.path.exists(vocab_txt_path):
            with open(vocab_txt_path, 'r', encoding='utf-8') as f:
                self.word_lexicon = f.read().splitlines()
        elif self.extracted_dir:
            vocab_in_dir = os.path.join(self.extracted_dir, 'vocab.txt')
            if os.path.exists(vocab_in_dir):
                with open(vocab_in_dir, 'r', encoding='utf-8') as f:
                    self.word_lexicon = f.read().splitlines()
        if not self.word_lexicon and self.zip_path and os.path.exists(self.zip_path):
            with zipfile.ZipFile(self.zip_path, 'r') as z:
                with z.open('vocab.txt') as f:
                    self.word_lexicon = f.read().decode('utf-8').splitlines()

        if not self.word_lexicon:
            raise ValueError(
                "Word lexicon (vocab.txt) could not be loaded. "
                "Provide vocab_txt_path=, or ensure vocab.txt exists in extracted_dir or zip_path."
            )
                    
        # Parse split mapping file (e.g. val.txt)
        txt_filename = f"{self.split}.txt"
        lines = []
        if self.extracted_dir and os.path.exists(os.path.join(self.extracted_dir, txt_filename)):
            with open(os.path.join(self.extracted_dir, txt_filename), 'r', encoding='utf-8') as f:
                lines = [l.strip() for l in f.read().splitlines() if l.strip()]
        elif self.zip_path and os.path.exists(self.zip_path):
            with zipfile.ZipFile(self.zip_path, 'r') as z:
                with z.open(txt_filename) as f:
                    lines = [l.strip() for l in f.read().decode('utf-8').splitlines() if l.strip()]
        else:
            raise FileNotFoundError(f"Could not locate {txt_filename} in zip or extracted directory.")
            
        self.records: List[Tuple[str, int, str]] = []
        for line_no, line in enumerate(lines, start=1):
            parts = line.split(',')
            if len(parts) != 2:
                continue
            img_rel_path = parts[0].strip()
            try:
                vocab_id = int(parts[1].strip())
            except ValueError:
                continue
                
            if 0 <= vocab_id < len(self.word_lexicon):
                raw_word = self.word_lexicon[vocab_id]
                word_text = unicodedata.normalize('NFC', raw_word) if self.normalize_unicode else raw_word
                self.records.append((img_rel_path, vocab_id, word_text))
                
        if max_samples and max_samples > 0:
            self.records = self.records[:max_samples]
            
        # Worker-isolated zipfile handles for low-RAM disk-backed loading
        self._main_zip = None
        self._nested_zip = None
        self._handle_pid = None
        self._cached_nested_zip_path = None

    def _ensure_disk_cached_nested_zip(self) -> str:
        """Streams nested split ZIP to disk cache (4 MB buffer) so RAM never buffers 3.75 GB archives."""
        if self._cached_nested_zip_path and os.path.exists(self._cached_nested_zip_path):
            return self._cached_nested_zip_path

        os.makedirs(self.cache_dir, exist_ok=True)
        st = os.stat(self.zip_path)
        zip_stem = os.path.basename(self.zip_path).replace(".", "_")
        cached_path = os.path.join(self.cache_dir, f"{zip_stem}_{st.st_size}_{self.split}.zip")
        if not os.path.exists(cached_path) or os.path.getsize(cached_path) == 0:
            tmp_path = f"{cached_path}.{os.getpid()}.tmp"
            with zipfile.ZipFile(self.zip_path, 'r') as mz:
                with mz.open(f"{self.split}.zip") as src, open(tmp_path, 'wb') as dst:
                    shutil.copyfileobj(src, dst, length=4 * 1024 * 1024)
            os.replace(tmp_path, cached_path)
        self._cached_nested_zip_path = cached_path
        return cached_path

    def _get_zip_handles(self):
        """Lazy process-safe disk-backed initialization of nested zip reader (<20 MB RAM)."""
        cur_pid = os.getpid()
        if self._handle_pid != cur_pid:
            self.close()
            self._handle_pid = cur_pid
        if self._nested_zip is None and self.zip_path:
            cached_split_zip = self._ensure_disk_cached_nested_zip()
            self._nested_zip = zipfile.ZipFile(cached_split_zip, 'r')
        return self._nested_zip

    def close(self):
        """Cleanly close any open ZIP archive handles."""
        if self._nested_zip is not None:
            try:
                self._nested_zip.close()
            except Exception:
                pass
            self._nested_zip = None
        if self._main_zip is not None:
            try:
                self._main_zip.close()
            except Exception:
                pass
            self._main_zip = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __del__(self):
        self.close()

    def __len__(self) -> int:
        return len(self.records)

    def _load_pil_image(self, img_rel_path: str) -> Image.Image:
        """Loads image cleanly from disk or disk-cached nested zip archive."""
        # 1. Check extracted directory on disk
        if self.extracted_dir:
            basename = os.path.basename(img_rel_path)
            candidates = [
                os.path.join(self.extracted_dir, self.split, self.split, basename), # e.g. train/train/21.jpg
                os.path.join(self.extracted_dir, img_rel_path),                     # e.g. train/21.jpg
                os.path.join(self.extracted_dir, self.split, basename),             # e.g. train/21.jpg
                os.path.join(self.extracted_dir, basename),                         # e.g. 21.jpg
            ]
            for cand in candidates:
                if os.path.exists(cand):
                    with Image.open(cand) as im:
                        return im.convert('L')
                    
            # Check if there is an unextracted nested zip in extracted_dir (e.g. train.zip)
            split_zip_candidate = os.path.join(self.extracted_dir, f"{self.split}.zip")
            if os.path.exists(split_zip_candidate):
                cur_pid = os.getpid()
                if self._handle_pid != cur_pid:
                    self.close()
                    self._handle_pid = cur_pid
                if self._nested_zip is None:
                    self._nested_zip = zipfile.ZipFile(split_zip_candidate, 'r')
                try:
                    with self._nested_zip.open(img_rel_path) as f, Image.open(f) as im:
                        return im.convert('L')
                except KeyError:
                    with self._nested_zip.open(basename) as f, Image.open(f) as im:
                        return im.convert('L')

        # 2. Fallback to disk-backed nested zip from main zip_path
        if self.zip_path:
            nested_z = self._get_zip_handles()
            basename = os.path.basename(img_rel_path)
            try:
                with nested_z.open(img_rel_path) as f, Image.open(f) as im:
                    return im.convert('L')
            except KeyError:
                with nested_z.open(basename) as f, Image.open(f) as im:
                    return im.convert('L')
                
        raise FileNotFoundError(
            f"Image '{img_rel_path}' not found in {self.extracted_dir} or zip archives. "
            f"Please verify that {self.split}.zip or the {self.split}/ folder exists."
        )

    def __getitem__(self, idx: int) -> Dict[str, Union[torch.Tensor, str, int]]:
        img_rel_path, vocab_id, word_text = self.records[idx]
        
        # 1. Load image as Grayscale PIL
        gray = self._load_pil_image(img_rel_path)
        orig_w, orig_h = gray.size
        
        # 2. Aspect-ratio preserving width scaling to target height (64px)
        # Ensure minimum width of 16px to guarantee valid downsampled CTC sequence length
        new_w = max(16, min(self.max_width, int(round(orig_w * self.target_height / max(1, orig_h)))))
        resized = gray.resize((new_w, self.target_height), Image.Resampling.BILINEAR)
        
        # 3. Invert and normalize to [0.0, 1.0] (handwritten stroke = 1.0, background = 0.0)
        img_np = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
        tensor_img = torch.from_numpy(img_np).unsqueeze(0) # (1, H, W)
        
        # 4. Character Token Encoding
        target_indices = self.vocab.encode(word_text)
        
        return {
            'image': tensor_img,
            'text': word_text,
            'target': torch.tensor(target_indices, dtype=torch.long),
            'target_length': len(target_indices),
            'width': new_w,
            'img_path': img_rel_path
        }

def pad_collate_fn(batch: List[Dict[str, Any]]) -> Dict[str, torch.Tensor]:
    """
    Collate function for variable-width word images.
    Pads each batch to the maximum width present in that specific batch (capped at multiple of 4).
    Calculates exact CTC input sequence lengths (T = padded_width // 4).
    """
    batch_size = len(batch)
    max_w = max(item['width'] for item in batch)
    
    # Pad to nearest multiple of 4 (since CNN downsamples width by factor of 4)
    if max_w % 4 != 0:
        max_w = ((max_w // 4) + 1) * 4
        
    target_height = batch[0]['image'].shape[1] # 64
    
    # Initialize padded batch with zeros (background after inversion is 0.0)
    padded_images = torch.zeros(batch_size, 1, target_height, max_w, dtype=torch.float32)
    
    targets = []
    target_lengths = []
    texts = []
    img_paths = []
    
    for i, item in enumerate(batch):
        w = item['width']
        padded_images[i, :, :, :w] = item['image']
        targets.extend(item['target'].tolist())
        target_lengths.append(item['target_length'])
        texts.append(item['text'])
        img_paths.append(item['img_path'])
        
    input_length = max_w // 4
    input_lengths = torch.full((batch_size,), fill_value=input_length, dtype=torch.long)
    
    return {
        'images': padded_images, # (B, 1, 64, max_w)
        'targets': torch.tensor(targets, dtype=torch.long), # 1D flattened targets
        'target_lengths': torch.tensor(target_lengths, dtype=torch.long),
        'input_lengths': input_lengths,
        'texts': texts,
        'img_paths': img_paths
    }
