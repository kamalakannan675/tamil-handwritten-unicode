// app.js - Lightweight Frontend Controller for Tamil Handwriting OCR

document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements - Input
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');
    const uploadBtn = document.getElementById('upload-btn');
    const dropzonePrompt = document.getElementById('dropzone-prompt');
    const previewContainer = document.getElementById('preview-container');
    const imagePreview = document.getElementById('image-preview');
    const fileMeta = document.getElementById('file-meta');
    const replaceUploadBtn = document.getElementById('replace-upload-btn');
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
    let selectionToken = 0;
    let isRecognizing = false;
    let isExporting = false;
    let preflightAbortController = null;
    let ocrAbortController = null;

    function setExportButtonsEnabled(enabled) {
        const allow = Boolean(enabled) && !isExporting;
        [copyBtn, exportTxtBtn, exportDocxBtn, exportPdfBtn].forEach(btn => {
            if (btn) btn.disabled = !allow;
        });
    }

    function clearPreviewState() {
        selectedFile = null;
        fileInput.value = '';
        imagePreview.src = '';
        if (fileMeta) {
            fileMeta.textContent = '';
            fileMeta.classList.add('hidden');
        }
        previewContainer.classList.add('hidden');
        dropzonePrompt.classList.remove('hidden');
        recognizeDocBtn.disabled = true;
    }

    function clearResults() {
        tamilEditor.value = '';
        if (statLines) statLines.textContent = '0';
        if (statWords) statWords.textContent = '0';
        if (statChars) statChars.textContent = '0';
        if (copyLabel) copyLabel.textContent = 'Copy Text';
        setExportButtonsEnabled(false);
        resultDisplay.classList.add('hidden');
        statsContainer.classList.add('hidden');
        emptyState.classList.remove('hidden');
    }

    function openImagePicker(e) {
        if (e) e.stopPropagation();
        // Reset value so re-selecting a modified file or replacing always triggers 'change'
        fileInput.value = '';
        fileInput.click();
    }

    if (uploadBtn) {
        uploadBtn.addEventListener('click', openImagePicker);
    }
    if (replaceUploadBtn) {
        replaceUploadBtn.addEventListener('click', openImagePicker);
    }

    dropzone.addEventListener('click', () => {
        if (!selectedFile) openImagePicker();
    });

    dropzone.addEventListener('keydown', (e) => {
        if ((e.key === 'Enter' || e.key === ' ') && !selectedFile) {
            e.preventDefault();
            openImagePicker();
        }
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

    removeImgBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        resetInput();
    });

    function isSupportedImageFile(file) {
        const validTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/bmp'];
        const extOk = file.name && /\.(png|jpe?g|bmp)$/i.test(file.name);
        if (extOk) return true;
        return Boolean(file.type && validTypes.includes(file.type.toLowerCase()));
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
        selectionToken += 1;
        const activeToken = selectionToken;
        if (preflightAbortController) {
            preflightAbortController.abort();
            preflightAbortController = null;
        }
        if (ocrAbortController) {
            ocrAbortController.abort();
            ocrAbortController = null;
        }
        setLoading(false);
        clearResults();
        hideError();
        hidePreflight();
        setStatusNote('');

        if (!isSupportedImageFile(file)) {
            clearPreviewState();
            showError('Unsupported image format. Please select a PNG, JPG, JPEG, or BMP file.');
            return;
        }

        const maxBytes = 10 * 1024 * 1024;
        if (file.size > maxBytes) {
            clearPreviewState();
            showError('Selected image exceeds the 10 MB maximum limit.');
            return;
        }

        selectedFile = file;
        recognizeDocBtn.disabled = false;
        if (replaceUploadBtn) {
            replaceUploadBtn.textContent = 'Replace Image';
        }
        if (fileMeta) {
            const sizeKb = Math.max(1, Math.round(file.size / 1024));
            fileMeta.textContent = `${file.name || 'handwritten_image.jpg'} (${sizeKb} KB)`;
            fileMeta.classList.remove('hidden');
        }

        const reader = new FileReader();
        reader.onload = (e) => {
            if (activeToken !== selectionToken || selectedFile !== file) return;
            imagePreview.src = e.target.result;
            dropzonePrompt.classList.add('hidden');
            previewContainer.classList.remove('hidden');
        };
        reader.readAsDataURL(file);

        // Run non-blocking pre-flight image quality check scoped to this selection token
        runPreflightCheck(file, activeToken);
    }

    async function runPreflightCheck(file, token) {
        const controller = (typeof AbortController !== 'undefined') ? new AbortController() : null;
        preflightAbortController = controller;
        if (!isRecognizing) {
            setStatusNote('Checking image readability and optimizing resolution if needed...');
        }
        let keptStatusMsg = 'Image ready. Click "Recognize Text" to process this image.';
        try {
            const formData = new FormData();
            formData.append('image', file);
            const fetchOpts = { method: 'POST', body: formData };
            if (controller) fetchOpts.signal = controller.signal;
            const response = await fetch('/api/ocr/preflight', fetchOpts);
            if (token !== selectionToken || selectedFile !== file) return;

            let data = null;
            try {
                data = await response.json();
            } catch (_) {
                data = null;
            }
            if (token !== selectionToken || selectedFile !== file) return;

            if (!response.ok) {
                if ((response.status === 413 || response.status === 415) && data && data.error) {
                    clearPreviewState();
                    clearResults();
                    keptStatusMsg = '';
                    showError(data.error);
                }
                return;
            }
            if (!data || !data.success) return;

            const opt = data.image_optimization;
            if (opt && opt.optimized && Array.isArray(opt.original_size) && Array.isArray(opt.prepared_size)) {
                keptStatusMsg = `High-resolution ${opt.format || 'image'} optimized safely (${opt.original_size[0]}×${opt.original_size[1]} → ${opt.prepared_size[0]}×${opt.prepared_size[1]}). Click "Recognize Text".`;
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
            if (e && e.name === 'AbortError') return;
            console.debug('Pre-flight check skipped:', e);
        } finally {
            if (preflightAbortController === controller) {
                preflightAbortController = null;
            }
            if (token === selectionToken && selectedFile === file && !isRecognizing) {
                setStatusNote(keptStatusMsg);
            }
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
        selectionToken += 1;
        if (preflightAbortController) {
            preflightAbortController.abort();
            preflightAbortController = null;
        }
        if (ocrAbortController) {
            ocrAbortController.abort();
            ocrAbortController = null;
        }
        setLoading(false);
        clearResults();
        clearPreviewState();
        setStatusNote('');
        hideError();
        hidePreflight();
    }

    // Recognize Text Execution
    recognizeDocBtn.addEventListener('click', async () => {
        if (!selectedFile || isRecognizing) return;

        const requestToken = selectionToken;
        const fileForRequest = selectedFile;
        if (ocrAbortController) {
            ocrAbortController.abort();
        }
        const controller = (typeof AbortController !== 'undefined') ? new AbortController() : null;
        ocrAbortController = controller;

        clearResults();
        setLoading(true);
        hideError();
        setStatusNote('Optimizing image, segmenting lines, and recognizing Tamil handwriting...');

        const formData = new FormData();
        formData.append('image', fileForRequest);

        try {
            const fetchOpts = { method: 'POST', body: formData };
            if (controller) fetchOpts.signal = controller.signal;
            const response = await fetch('/api/ocr/document', fetchOpts);
            if (requestToken !== selectionToken || selectedFile !== fileForRequest) return;

            const resText = await response.text();
            if (requestToken !== selectionToken || selectedFile !== fileForRequest) return;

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
            if (err && err.name === 'AbortError') return;
            if (requestToken !== selectionToken || selectedFile !== fileForRequest) return;
            setStatusNote('');
            showError(err.message || 'An error occurred during recognition.');
        } finally {
            if (ocrAbortController === controller) {
                ocrAbortController = null;
            }
            if (requestToken === selectionToken && selectedFile === fileForRequest) {
                setLoading(false);
            }
        }
    });

    function updateEditorStats() {
        const val = tamilEditor.value || '';
        if (statChars) {
            statChars.textContent = Array.from(val).length;
        }
        if (statLines) {
            const nonEmptyLines = val ? val.split('\n').filter(l => l.trim().length > 0).length : 0;
            statLines.textContent = nonEmptyLines;
        }
        if (statWords) {
            const trimmed = val.trim();
            statWords.textContent = trimmed ? trimmed.split(/\s+/).length : 0;
        }
    }

    tamilEditor.addEventListener('input', () => {
        updateEditorStats();
        setExportButtonsEnabled(Boolean(tamilEditor.value && tamilEditor.value.trim()));
    });

    function displayResults(data) {
        emptyState.classList.add('hidden');
        resultDisplay.classList.remove('hidden');
        statsContainer.classList.remove('hidden');

        const finalText = (typeof data.enhanced_text === 'string')
            ? data.enhanced_text
            : (typeof data.original_text === 'string' ? data.original_text : (data.full_text || ''));

        tamilEditor.value = finalText;
        updateEditorStats();
        setExportButtonsEnabled(Boolean(finalText && finalText.trim()));
    }

    function setLoading(isLoading) {
        isRecognizing = Boolean(isLoading);
        recognizeDocBtn.disabled = isRecognizing || !selectedFile;
        recognizeDocBtn.setAttribute('aria-busy', isRecognizing ? 'true' : 'false');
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
        if (typeof errorAlert.scrollIntoView === 'function') {
            errorAlert.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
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
        if (isExporting) return;
        const text = tamilEditor.value;
        if (!text || !text.trim()) {
            showError('No recognized text available for export.');
            return;
        }

        const origText = buttonEl ? buttonEl.textContent : '';
        isExporting = true;
        setExportButtonsEnabled(false);
        if (buttonEl) {
            buttonEl.textContent = 'Preparing...';
            buttonEl.setAttribute('aria-busy', 'true');
        }
        hideError();
        setStatusNote(`Preparing ${defaultFilename}...`);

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
            setStatusNote(`Exported ${defaultFilename}.`);
        } catch (e) {
            setStatusNote('');
            showError(e.message || 'File export failed.');
        } finally {
            isExporting = false;
            if (buttonEl) {
                buttonEl.textContent = origText;
                buttonEl.setAttribute('aria-busy', 'false');
            }
            setExportButtonsEnabled(Boolean(tamilEditor.value && tamilEditor.value.trim()));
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
