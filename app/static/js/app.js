// app.js - Lightweight Frontend Controller for Tamil Handwriting OCR

document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements - Input
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');
    const cameraInput = document.getElementById('camera-input');
    const browseBtn = document.getElementById('browse-btn');
    const cameraBtn = document.getElementById('camera-btn');
    const dropzonePrompt = document.getElementById('dropzone-prompt');
    const previewContainer = document.getElementById('preview-container');
    const imagePreview = document.getElementById('image-preview');
    const fileMeta = document.getElementById('file-meta');
    const replaceImgBtn = document.getElementById('replace-img-btn');
    const retakePhotoBtn = document.getElementById('retake-photo-btn');
    const removeImgBtn = document.getElementById('remove-img-btn');
    const recognizeDocBtn = document.getElementById('recognize-doc-btn');
    const uploadSpinner = document.getElementById('upload-spinner');
    const ocrStatus = document.getElementById('ocr-status');
    const errorAlert = document.getElementById('error-alert');
    const errorMessage = document.getElementById('error-message');
    const preflightAlert = document.getElementById('preflight-alert');
    const preflightTitle = document.getElementById('preflight-title');
    const preflightMessage = document.getElementById('preflight-message');

    // DOM Elements - Output
    const emptyState = document.getElementById('empty-state');
    const resultDisplay = document.getElementById('result-display');
    const statsContainer = document.getElementById('stats-container');
    const statLines = document.getElementById('stat-lines');
    const statWords = document.getElementById('stat-words');
    const statChars = document.getElementById('stat-chars');
    const tamilEditor = document.getElementById('tamil-editor');

    // Action Buttons
    const copyBtn = document.getElementById('copy-btn');
    const copyLabel = document.getElementById('copy-label');
    const exportTxtBtn = document.getElementById('export-txt-btn');
    const exportDocxBtn = document.getElementById('export-docx-btn');
    const exportPdfBtn = document.getElementById('export-pdf-btn');

    let selectedFile = null;

    // Browse, Camera & Replace triggers
    browseBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        fileInput.click();
    });

    if (cameraBtn && cameraInput) {
        cameraBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            cameraInput.click();
        });
    }

    if (replaceImgBtn) {
        replaceImgBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            fileInput.click();
        });
    }

    if (retakePhotoBtn && cameraInput) {
        retakePhotoBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            cameraInput.click();
        });
    }

    dropzone.addEventListener('click', () => {
        if (!selectedFile) fileInput.click();
    });

    // Drag and Drop
    ['dragenter', 'dragover'].forEach(name => {
        dropzone.addEventListener(name, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.add('drag-over');
        });
    });

    ['dragleave', 'drop'].forEach(name => {
        dropzone.addEventListener(name, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.remove('drag-over');
        });
    });

    dropzone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files && files.length > 0) {
            handleFileSelection(files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files && e.target.files.length > 0) {
            handleFileSelection(e.target.files[0]);
        }
    });

    if (cameraInput) {
        cameraInput.addEventListener('change', (e) => {
            if (e.target.files && e.target.files.length > 0) {
                handleFileSelection(e.target.files[0]);
            }
        });
    }

    removeImgBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        resetInput();
    });

    function isSupportedImageFile(file) {
        const validTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/bmp'];
        const mimeOk = file.type && validTypes.includes(file.type.toLowerCase());
        const extOk = file.name && /\.(png|jpe?g|bmp)$/i.test(file.name);
        return Boolean(mimeOk || (!file.type && extOk));
    }

    function setStatusNote(msg) {
        if (!ocrStatus) return;
        if (msg) {
            ocrStatus.textContent = msg;
            ocrStatus.classList.remove('hidden');
        } else {
            ocrStatus.textContent = '';
            ocrStatus.classList.add('hidden');
        }
    }

    function handleFileSelection(file) {
        hideError();
        hidePreflight();
        setStatusNote('');

        if (!isSupportedImageFile(file)) {
            showError('Please select a valid image file (PNG, JPG, JPEG, BMP).');
            return;
        }

        const maxBytes = 10 * 1024 * 1024;
        if (file.size > maxBytes) {
            showError('Selected image exceeds the 10 MB maximum limit.');
            return;
        }

        selectedFile = file;
        if (fileMeta) {
            const sizeKb = Math.max(1, Math.round(file.size / 1024));
            fileMeta.textContent = `${file.name || 'camera_capture.jpg'} (${sizeKb} KB)`;
            fileMeta.classList.remove('hidden');
        }

        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            dropzonePrompt.classList.add('hidden');
            previewContainer.classList.remove('hidden');
            recognizeDocBtn.disabled = false;
        };
        reader.readAsDataURL(file);

        // Run non-blocking pre-flight image quality check
        runPreflightCheck(file);
    }

    async function runPreflightCheck(file) {
        setStatusNote('Checking image readability and optimizing resolution if needed...');
        let keptStatusMsg = '';
        try {
            const formData = new FormData();
            formData.append('image', file);
            const response = await fetch('/api/ocr/preflight', {
                method: 'POST',
                body: formData
            });
            let data = null;
            try {
                data = await response.json();
            } catch (_) {
                data = null;
            }
            if (!response.ok) {
                if ((response.status === 413 || response.status === 415) && data && data.error) {
                    showError(data.error);
                }
                return;
            }
            if (!data || !data.success) return;

            const opt = data.image_optimization;
            if (opt && opt.optimized && Array.isArray(opt.original_size) && Array.isArray(opt.prepared_size)) {
                keptStatusMsg = `High-resolution ${opt.format || 'image'} optimized safely (${opt.original_size[0]}×${opt.original_size[1]} → ${opt.prepared_size[0]}×${opt.prepared_size[1]}).`;
            }

            if (data.quality_status === 'severe_low_res') {
                showPreflight(
                    'Very small handwriting detected',
                    data.warning || 'Some text lines are very small, so Tamil characters or vowel marks may be misrecognized. For better results, take a closer, well-lit photograph. You can still continue with this image.'
                );
            } else if (data.quality_status === 'caution_low_res') {
                showPreflight(
                    'Low-resolution handwriting detected',
                    data.warning || 'Some text lines are small, so Tamil characters or vowel marks may be misrecognized. For better results, take a closer, well-lit photograph. You can still continue with this image.'
                );
            } else if (data.quality_status === 'no_text_detected') {
                showPreflight(
                    'No clear text lines detected',
                    data.warning || 'No clear text lines detected. Please ensure the document is clear and well-lit. You can still continue with this image.'
                );
            } else {
                hidePreflight();
            }
        } catch (e) {
            // Advisory pre-flight check should never block normal OCR execution
            console.debug('Pre-flight check skipped:', e);
        } finally {
            setStatusNote(keptStatusMsg);
        }
    }

    function showPreflight(title, msg) {
        if (!preflightAlert) return;
        preflightTitle.textContent = title;
        preflightMessage.textContent = msg;
        preflightAlert.classList.remove('hidden');
    }

    function hidePreflight() {
        if (!preflightAlert) return;
        preflightAlert.classList.add('hidden');
    }

    function resetInput() {
        selectedFile = null;
        fileInput.value = '';
        if (cameraInput) cameraInput.value = '';
        imagePreview.src = '';
        if (fileMeta) {
            fileMeta.textContent = '';
            fileMeta.classList.add('hidden');
        }
        previewContainer.classList.add('hidden');
        dropzonePrompt.classList.remove('hidden');
        recognizeDocBtn.disabled = true;
        setStatusNote('');
        hideError();
        hidePreflight();
    }

    // Recognize Text Execution
    recognizeDocBtn.addEventListener('click', async () => {
        if (!selectedFile) return;

        setLoading(true);
        hideError();
        setStatusNote('Optimizing image, segmenting lines, and recognizing Tamil handwriting...');

        const formData = new FormData();
        formData.append('image', selectedFile);

        try {
            const response = await fetch('/api/ocr/document', {
                method: 'POST',
                body: formData
            });

            const resText = await response.text();
            let data;
            try {
                data = JSON.parse(resText);
            } catch (jsonErr) {
                const cleanMsg = resText.replace(/<[^>]*>?/gm, ' ').replace(/\s+/g, ' ').trim();
                throw new Error(cleanMsg || `Server error (HTTP ${response.status})`);
            }

            if (!response.ok || !data.success) {
                throw new Error(data.error || 'Failed to process document.');
            }

            displayResults(data);
            const opt = data.image_optimization;
            const optSuffix = (opt && opt.optimized && Array.isArray(opt.original_size) && Array.isArray(opt.prepared_size))
                ? ` (optimized ${opt.original_size[0]}×${opt.original_size[1]} → ${opt.prepared_size[0]}×${opt.prepared_size[1]})`
                : '';
            setStatusNote(`Done: ${data.total_lines || 0} line(s), ${data.total_words || 0} word(s)${optSuffix}.`);
        } catch (err) {
            setStatusNote('');
            showError(err.message || 'An error occurred during recognition.');
        } finally {
            setLoading(false);
        }
    });

    function updateCharCount() {
        if (statChars) {
            statChars.textContent = Array.from(tamilEditor.value || '').length;
        }
    }

    tamilEditor.addEventListener('input', updateCharCount);

    function displayResults(data) {
        emptyState.classList.add('hidden');
        resultDisplay.classList.remove('hidden');
        statsContainer.classList.remove('hidden');

        statLines.textContent = data.total_lines || 0;
        statWords.textContent = data.total_words || 0;
        tamilEditor.value = data.full_text || '';
        updateCharCount();
    }

    function setLoading(isLoading) {
        recognizeDocBtn.disabled = isLoading;
        if (isLoading) {
            uploadSpinner.classList.remove('hidden');
            recognizeDocBtn.querySelector('.btn-text').textContent = 'Recognizing Text...';
        } else {
            uploadSpinner.classList.add('hidden');
            recognizeDocBtn.querySelector('.btn-text').textContent = 'Recognize Text';
        }
    }

    function showError(msg) {
        errorMessage.textContent = msg;
        errorAlert.classList.remove('hidden');
    }

    function hideError() {
        errorAlert.classList.add('hidden');
    }

    // Copy to Clipboard with Visual Feedback
    copyBtn.addEventListener('click', async () => {
        const text = tamilEditor.value;
        if (!text) return;

        try {
            if (navigator.clipboard && navigator.clipboard.writeText) {
                await navigator.clipboard.writeText(text);
            } else {
                tamilEditor.select();
                document.execCommand('copy');
            }
            copyLabel.textContent = 'Copied!';
            setTimeout(() => {
                copyLabel.textContent = 'Copy Text';
            }, 2000);
        } catch (err) {
            showError('Unable to copy text to clipboard.');
        }
    });

    // File Exports (TXT, DOCX, PDF)
    async function triggerExport(url, defaultFilename, buttonEl) {
        const text = tamilEditor.value;
        if (!text) {
            showError('No recognized text available for export.');
            return;
        }

        const origText = buttonEl ? buttonEl.textContent : '';
        if (buttonEl) {
            buttonEl.disabled = true;
            buttonEl.textContent = 'Preparing...';
        }

        try {
            const resp = await fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: text })
            });

            if (!resp.ok) {
                const errJson = await resp.json().catch(() => ({}));
                throw new Error(errJson.error || `Export failed (HTTP ${resp.status})`);
            }

            const blob = await resp.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = downloadUrl;
            a.download = defaultFilename;
            document.body.appendChild(a);
            a.click();
            setTimeout(() => window.URL.revokeObjectURL(downloadUrl), 1500);
            a.remove();
        } catch (e) {
            showError(e.message || 'File export failed.');
        } finally {
            if (buttonEl) {
                buttonEl.disabled = false;
                buttonEl.textContent = origText;
            }
        }
    }

    exportTxtBtn.addEventListener('click', () => {
        triggerExport('/api/export/txt', 'tamil_handwritten_ocr.txt', exportTxtBtn);
    });

    exportDocxBtn.addEventListener('click', () => {
        triggerExport('/api/export/docx', 'tamil_handwritten_ocr.docx', exportDocxBtn);
    });

    exportPdfBtn.addEventListener('click', () => {
        triggerExport('/api/export/pdf', 'tamil_handwritten_ocr.pdf', exportPdfBtn);
    });
});
