// static/js/flashcards.js - Multi-Input Flashcard Generator Client

document.addEventListener('DOMContentLoaded', () => {
    const generatorForm = document.getElementById('generatorForm');
    if (!generatorForm) return;

    // Mode Selector & Sections
    const modeRadios = document.querySelectorAll('input[name="inputMethod"]');
    const sectionText = document.getElementById('sectionText');
    const sectionPdf = document.getElementById('sectionPdf');
    const sectionImage = document.getElementById('sectionImage');

    // Text Mode Elements
    const topicInput = document.getElementById('topic');
    const subjectInput = document.getElementById('subject');
    const sourceTextInput = document.getElementById('sourceText');

    // PDF Mode Elements
    const pdfDropZone = document.getElementById('pdfDropZone');
    const pdfFileInput = document.getElementById('pdfFileInput');
    const browsePdfBtn = document.getElementById('browsePdfBtn');
    const pdfSelectedCard = document.getElementById('pdfSelectedCard');
    const pdfFileName = document.getElementById('pdfFileName');
    const pdfFileSize = document.getElementById('pdfFileSize');
    const removePdfBtn = document.getElementById('removePdfBtn');
    const pdfTopicInput = document.getElementById('pdfTopic');
    const pdfSubjectInput = document.getElementById('pdfSubject');

    // Image Mode Elements
    const imageDropZone = document.getElementById('imageDropZone');
    const imageFileInput = document.getElementById('imageFileInput');
    const browseImageBtn = document.getElementById('browseImageBtn');
    const imageSelectedCard = document.getElementById('imageSelectedCard');
    const imageFileName = document.getElementById('imageFileName');
    const imageFileSize = document.getElementById('imageFileSize');
    const imagePreviewImg = document.getElementById('imagePreviewImg');
    const removeImageBtn = document.getElementById('removeImageBtn');
    const imageTopicInput = document.getElementById('imageTopic');
    const imageSubjectInput = document.getElementById('imageSubject');

    // Shared Configuration
    const difficultySelect = document.getElementById('difficulty');
    const numCardsSelect = document.getElementById('numCards');
    const generateBtn = document.getElementById('generateBtn');
    const generateBtnText = document.getElementById('generateBtnText');

    // Output Elements
    const emptyState = document.getElementById('emptyState');
    const loadingState = document.getElementById('loadingState');
    const loadingHeading = document.getElementById('loadingHeading');
    const loadingSubtext = document.getElementById('loadingSubtext');
    const resultsState = document.getElementById('resultsState');
    const resultTopic = document.getElementById('resultTopic');
    const resultCount = document.getElementById('resultCount');
    const resultSourceBadge = document.getElementById('resultSourceBadge');
    const flashcardsList = document.getElementById('flashcardsList');
    const saveDeckBtn = document.getElementById('saveDeckBtn');

    // Error State Elements
    const errorState = document.getElementById('errorState');
    const errorTitle = document.getElementById('errorTitle');
    const errorMessage = document.getElementById('errorMessage');
    const errorAdviceBox = document.getElementById('errorAdviceBox');
    const errorAdviceTitle = document.getElementById('errorAdviceTitle');
    const errorAdviceText = document.getElementById('errorAdviceText');
    const errorIcon = document.getElementById('errorIcon');
    const errorDismissBtn = document.getElementById('errorDismissBtn');
    const errorRetryBtn = document.getElementById('errorRetryBtn');
    const errorRetryText = document.getElementById('errorRetryText');

    // Internal State
    let currentMode = 'text';
    let selectedPdfFile = null;
    let selectedImageFile = null;
    let generatedCards = [];
    let currentTopic = '';
    let currentSubject = '';
    let currentSourceText = '';
    let currentDifficulty = '';

    // --- 1. Mode Switching Logic ---
    modeRadios.forEach(radio => {
        radio.addEventListener('change', () => {
            currentMode = radio.value;
            switchModeUI(currentMode);
        });
    });

    function switchModeUI(mode) {
        if (sectionText) sectionText.classList.toggle('d-none', mode !== 'text');
        if (sectionPdf) sectionPdf.classList.toggle('d-none', mode !== 'pdf');
        if (sectionImage) sectionImage.classList.toggle('d-none', mode !== 'image');

        if (generateBtnText) {
            if (mode === 'text') {
                generateBtnText.innerHTML = '<i class="fas fa-magic me-2"></i>Generate from Notes';
            } else if (mode === 'pdf') {
                generateBtnText.innerHTML = '<i class="fas fa-file-pdf me-2"></i>Analyze PDF & Generate';
            } else if (mode === 'image') {
                generateBtnText.innerHTML = '<i class="fas fa-image me-2"></i>Analyze Image & Generate';
            }
        }
    }

    // Helper: Format bytes to human readable string
    function formatBytes(bytes) {
        if (!bytes || bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
    }

    // --- 2. PDF Drag & Drop and File Handling ---
    if (browsePdfBtn && pdfFileInput) {
        browsePdfBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            pdfFileInput.click();
        });
    }

    if (pdfDropZone && pdfFileInput) {
        pdfDropZone.addEventListener('click', () => pdfFileInput.click());

        ['dragenter', 'dragover'].forEach(eventName => {
            pdfDropZone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                pdfDropZone.classList.add('dragover');
            });
        });

        ['dragleave', 'drop'].forEach(eventName => {
            pdfDropZone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                pdfDropZone.classList.remove('dragover');
            });
        });

        pdfDropZone.addEventListener('drop', (e) => {
            const dt = e.dataTransfer;
            if (dt && dt.files && dt.files.length > 0) {
                handlePdfSelection(dt.files[0]);
            }
        });

        pdfFileInput.addEventListener('change', () => {
            if (pdfFileInput.files && pdfFileInput.files.length > 0) {
                handlePdfSelection(pdfFileInput.files[0]);
            }
        });
    }

    function handlePdfSelection(file) {
        if (!file.name.toLowerCase().endsWith('.pdf') && file.type !== 'application/pdf') {
            alert('Please select a valid PDF document (.pdf).');
            return;
        }

        const maxBytes = 15 * 1024 * 1024; // 15 MB
        if (file.size > maxBytes) {
            alert(`The selected PDF exceeds the 15MB file size limit (${formatBytes(file.size)}). Please choose a smaller document.`);
            return;
        }

        selectedPdfFile = file;
        if (pdfFileName) pdfFileName.textContent = file.name;
        if (pdfFileSize) pdfFileSize.textContent = formatBytes(file.size);

        if (pdfDropZone) pdfDropZone.classList.add('d-none');
        if (pdfSelectedCard) pdfSelectedCard.classList.remove('d-none');

        // Auto-fill topic placeholder or value if empty
        if (pdfTopicInput && !pdfTopicInput.value.trim()) {
            const cleanName = file.name.replace(/\.[^/.]+$/, '').replace(/[-_]/g, ' ');
            pdfTopicInput.placeholder = `e.g. ${cleanName}`;
        }
    }

    if (removePdfBtn) {
        removePdfBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            selectedPdfFile = null;
            if (pdfFileInput) pdfFileInput.value = '';
            if (pdfDropZone) pdfDropZone.classList.remove('d-none');
            if (pdfSelectedCard) pdfSelectedCard.classList.add('d-none');
        });
    }

    // --- 3. Image Drag & Drop and Preview Handling ---
    if (browseImageBtn && imageFileInput) {
        browseImageBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            imageFileInput.click();
        });
    }

    if (imageDropZone && imageFileInput) {
        imageDropZone.addEventListener('click', () => imageFileInput.click());

        ['dragenter', 'dragover'].forEach(eventName => {
            imageDropZone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                imageDropZone.classList.add('dragover');
            });
        });

        ['dragleave', 'drop'].forEach(eventName => {
            imageDropZone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                imageDropZone.classList.remove('dragover');
            });
        });

        imageDropZone.addEventListener('drop', (e) => {
            const dt = e.dataTransfer;
            if (dt && dt.files && dt.files.length > 0) {
                handleImageSelection(dt.files[0]);
            }
        });

        imageFileInput.addEventListener('change', () => {
            if (imageFileInput.files && imageFileInput.files.length > 0) {
                handleImageSelection(imageFileInput.files[0]);
            }
        });
    }

    function handleImageSelection(file) {
        const allowedExtensions = ['.jpg', '.jpeg', '.png', '.webp'];
        const fileNameLower = file.name.toLowerCase();
        const hasValidExt = allowedExtensions.some(ext => fileNameLower.endsWith(ext));

        if (!hasValidExt && !file.type.startsWith('image/')) {
            alert('Please select a valid image file (JPG, PNG, or WEBP).');
            return;
        }

        const maxBytes = 10 * 1024 * 1024; // 10 MB
        if (file.size > maxBytes) {
            alert(`The selected image exceeds the 10MB limit (${formatBytes(file.size)}). Please choose a smaller image.`);
            return;
        }

        selectedImageFile = file;
        if (imageFileName) imageFileName.textContent = file.name;
        if (imageFileSize) imageFileSize.textContent = formatBytes(file.size);

        // Preview thumbnail via FileReader
        const reader = new FileReader();
        reader.onload = (e) => {
            if (imagePreviewImg) {
                imagePreviewImg.src = e.target.result;
            }
            if (imageDropZone) imageDropZone.classList.add('d-none');
            if (imageSelectedCard) imageSelectedCard.classList.remove('d-none');
        };
        reader.readAsDataURL(file);

        // Auto-fill topic placeholder if empty
        if (imageTopicInput && !imageTopicInput.value.trim()) {
            const cleanName = file.name.replace(/\.[^/.]+$/, '').replace(/[-_]/g, ' ');
            imageTopicInput.placeholder = `e.g. ${cleanName}`;
        }
    }

    if (removeImageBtn) {
        removeImageBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            selectedImageFile = null;
            if (imageFileInput) imageFileInput.value = '';
            if (imagePreviewImg) imagePreviewImg.src = '';
            if (imageDropZone) imageDropZone.classList.remove('d-none');
            if (imageSelectedCard) imageSelectedCard.classList.add('d-none');
        });
    }

    // --- 4. Form Submission & Generation ---
    generatorForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const difficulty = difficultySelect ? difficultySelect.value : 'Mixed';
        const numCards = numCardsSelect ? numCardsSelect.value : 5;

        const formData = new FormData();
        formData.append('input_type', currentMode);
        formData.append('difficulty', difficulty);
        formData.append('num_cards', numCards);

        // Mode specific validation & payload population
        if (currentMode === 'text') {
            const topic = topicInput ? topicInput.value.trim() : '';
            const subject = subjectInput ? subjectInput.value.trim() : '';
            const text = sourceTextInput ? sourceTextInput.value.trim() : '';

            if (!topic) {
                alert('Please enter a topic for your flashcards.');
                if (topicInput) topicInput.focus();
                return;
            }
            if (!text) {
                alert('Please paste the study notes or theory text to generate cards from.');
                if (sourceTextInput) sourceTextInput.focus();
                return;
            }

            formData.append('topic', topic);
            formData.append('subject', subject);
            formData.append('text', text);

            if (loadingHeading) loadingHeading.textContent = 'AI is reading your study notes...';
            if (loadingSubtext) loadingSubtext.textContent = 'Extracting key concepts, definitions, and questions...';

        } else if (currentMode === 'pdf') {
            if (!selectedPdfFile) {
                alert('Please choose or drag-and-drop a PDF document before generating.');
                return;
            }

            const topic = pdfTopicInput ? pdfTopicInput.value.trim() : '';
            const subject = pdfSubjectInput ? pdfSubjectInput.value.trim() : '';

            formData.append('file', selectedPdfFile);
            formData.append('topic', topic);
            formData.append('subject', subject || 'PDF Document');

            if (loadingHeading) loadingHeading.textContent = 'AI is analyzing your PDF document...';
            if (loadingSubtext) loadingSubtext.textContent = 'Reading multi-page content & synthesizing flashcards...';

        } else if (currentMode === 'image') {
            if (!selectedImageFile) {
                alert('Please choose or drag-and-drop an image of your study notes or diagram.');
                return;
            }

            const topic = imageTopicInput ? imageTopicInput.value.trim() : '';
            const subject = imageSubjectInput ? imageSubjectInput.value.trim() : '';

            formData.append('file', selectedImageFile);
            formData.append('topic', topic);
            formData.append('subject', subject || 'Notes Image');

            if (loadingHeading) loadingHeading.textContent = 'AI Vision is analyzing your notes...';
            if (loadingSubtext) loadingSubtext.textContent = 'Transcribing handwriting, text, formulas, and diagrams...';
        }

        // Show Loading State
        if (generateBtn) generateBtn.disabled = true;
        if (generateBtnText) generateBtnText.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Analyzing & Generating...';

        if (emptyState) emptyState.classList.add('d-none');
        if (resultsState) resultsState.classList.add('d-none');
        if (errorState) errorState.classList.add('d-none');
        if (loadingState) loadingState.classList.remove('d-none');

        try {
            const response = await fetch('/api/generate', {
                method: 'POST',
                body: formData
            });

            // Handle session expiry redirect
            if (response.redirected && response.url.includes('/login')) {
                showErrorState({
                    error: 'Your session has expired. Please refresh the page and log in again.',
                    error_type: 'api_key_invalid',
                    status_code: 401
                });
                return;
            }

            const contentType = response.headers.get('content-type');
            if (!contentType || !contentType.includes('application/json')) {
                showErrorState({
                    error: 'Server returned an unexpected response. Please refresh the page and verify you are logged in.',
                    error_type: 'service_unavailable',
                    status_code: 503
                });
                return;
            }

            const data = await response.json();

            if (response.ok && data.flashcards) {
                generatedCards = data.flashcards;
                currentTopic = data.topic;
                currentSubject = data.subject || 'General';
                currentSourceText = data.text || '';
                currentDifficulty = difficulty;

                displayResults(data);
            } else {
                showErrorState(data);
            }
        } catch (error) {
            console.error('Error generating flashcards:', error);
            showErrorState({
                error: error.message || 'Failed to connect to the server.',
                error_type: 'service_unavailable',
                status_code: 503,
                details: 'Please check your internet connection or verify the application server is running.'
            });
        } finally {
            if (generateBtn) generateBtn.disabled = false;
            switchModeUI(currentMode);
        }
    });

    // --- Error State Actions & Display Handler ---
    if (errorDismissBtn) {
        errorDismissBtn.addEventListener('click', () => {
            if (errorState) errorState.classList.add('d-none');
            if (emptyState) emptyState.classList.remove('d-none');
        });
    }

    if (errorRetryBtn) {
        errorRetryBtn.addEventListener('click', () => {
            if (errorRetryBtn.disabled) return;
            if (generatorForm) {
                generatorForm.requestSubmit();
            }
        });
    }

    function showErrorState(err) {
        if (loadingState) loadingState.classList.add('d-none');
        if (resultsState) resultsState.classList.add('d-none');
        if (emptyState) emptyState.classList.add('d-none');
        if (errorState) errorState.classList.remove('d-none');

        const errType = err.error_type || '';
        const statusCode = err.status_code || 0;
        const retryAfter = err.retry_after;
        const details = err.details || '';
        const message = err.error || err.message || 'An unexpected error occurred.';

        // Clear existing retry timer if any
        if (window._retryCountdownInterval) {
            clearInterval(window._retryCountdownInterval);
            window._retryCountdownInterval = null;
        }

        if (errorRetryBtn) errorRetryBtn.classList.add('d-none');
        if (errorAdviceBox) errorAdviceBox.classList.add('d-none');

        // 1. Quota / Rate Limit (HTTP 429)
        if (statusCode === 429 || errType === 'rate_limit_exceeded') {
            if (errorIcon) errorIcon.className = 'fas fa-clock fa-3x text-warning';
            if (errorTitle) errorTitle.textContent = 'API Quota / Rate Limit Exceeded';
            if (errorMessage) errorMessage.textContent = message;

            if (errorAdviceBox && details) {
                errorAdviceBox.classList.remove('d-none');
                if (errorAdviceTitle) errorAdviceTitle.textContent = 'Quota Details & Next Steps:';
                if (errorAdviceText) errorAdviceText.innerHTML = escapeHtml(details).replace(/\n/g, '<br>');
            }

            // If short retry window (<= 120s), display countdown
            if (retryAfter && retryAfter > 0 && retryAfter <= 120) {
                if (errorRetryBtn) {
                    errorRetryBtn.classList.remove('d-none');
                    errorRetryBtn.disabled = true;
                    let remaining = retryAfter;
                    if (errorRetryText) errorRetryText.textContent = `Retry in ${remaining}s`;

                    window._retryCountdownInterval = setInterval(() => {
                        remaining--;
                        if (remaining <= 0) {
                            clearInterval(window._retryCountdownInterval);
                            window._retryCountdownInterval = null;
                            errorRetryBtn.disabled = false;
                            if (errorRetryText) errorRetryText.textContent = 'Retry Request';
                        } else {
                            if (errorRetryText) errorRetryText.textContent = `Retry in ${remaining}s`;
                        }
                    }, 1000);
                }
            } else if (!retryAfter || retryAfter <= 0) {
                if (errorRetryBtn) {
                    errorRetryBtn.classList.remove('d-none');
                    errorRetryBtn.disabled = false;
                    if (errorRetryText) errorRetryText.textContent = 'Try Again';
                }
            }
        }
        // 2. Missing or Invalid API Key (HTTP 401)
        else if (statusCode === 401 || errType === 'api_key_invalid') {
            if (errorIcon) errorIcon.className = 'fas fa-key fa-3x text-danger';
            if (errorTitle) errorTitle.textContent = 'Gemini API Key Required';
            if (errorMessage) errorMessage.textContent = message;

            if (errorAdviceBox && details) {
                errorAdviceBox.classList.remove('d-none');
                if (errorAdviceTitle) errorAdviceTitle.textContent = 'Setup Instructions:';
                if (errorAdviceText) errorAdviceText.innerHTML = escapeHtml(details);
            }
        }
        // 3. Model Not Found or Unsupported (HTTP 404)
        else if (statusCode === 404 || errType === 'model_not_found') {
            if (errorIcon) errorIcon.className = 'fas fa-cube fa-3x text-warning';
            if (errorTitle) errorTitle.textContent = 'Model Not Found or Deprecated';
            if (errorMessage) errorMessage.textContent = message;

            if (errorAdviceBox && details) {
                errorAdviceBox.classList.remove('d-none');
                if (errorAdviceTitle) errorAdviceTitle.textContent = 'Supported Models:';
                if (errorAdviceText) errorAdviceText.innerHTML = escapeHtml(details);
            }
        }
        // 4. Service Unavailable / Network Timeout (HTTP 503)
        else if (statusCode === 503 || errType === 'service_unavailable') {
            if (errorIcon) errorIcon.className = 'fas fa-wifi fa-3x text-danger';
            if (errorTitle) errorTitle.textContent = 'Service Temporarily Unavailable';
            if (errorMessage) errorMessage.textContent = message;

            if (errorAdviceBox && details) {
                errorAdviceBox.classList.remove('d-none');
                if (errorAdviceTitle) errorAdviceTitle.textContent = 'Network Status:';
                if (errorAdviceText) errorAdviceText.innerHTML = escapeHtml(details);
            }

            if (errorRetryBtn) {
                errorRetryBtn.classList.remove('d-none');
                errorRetryBtn.disabled = false;
                if (errorRetryText) errorRetryText.textContent = 'Try Again';
            }
        }
        // 5. Invalid Input / Validation Error (HTTP 400)
        else {
            if (errorIcon) errorIcon.className = 'fas fa-exclamation-circle fa-3x text-danger';
            if (errorTitle) errorTitle.textContent = 'Input or Document Issue';
            if (errorMessage) errorMessage.textContent = message;

            if (errorAdviceBox && details) {
                errorAdviceBox.classList.remove('d-none');
                if (errorAdviceTitle) errorAdviceTitle.textContent = 'Tip:';
                if (errorAdviceText) errorAdviceText.innerHTML = escapeHtml(details);
            }
        }
    }

    // Helper function to escape HTML special characters
    function escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    // --- 5. Display Flashcard Results ---
    function displayResults(data) {
        if (loadingState) loadingState.classList.add('d-none');
        if (resultsState) resultsState.classList.remove('d-none');

        if (resultTopic) resultTopic.textContent = data.topic || 'Flashcard Deck';
        if (resultCount) resultCount.textContent = `${data.flashcards ? data.flashcards.length : 0} Cards Generated`;

        // Format Source Badge
        if (resultSourceBadge) {
            if (data.input_type === 'pdf') {
                const pages = data.stats?.page_count ? ` (${data.stats.page_count} pages)` : '';
                resultSourceBadge.innerHTML = `<i class="fas fa-file-pdf text-danger me-1"></i> Document: ${escapeHtml(data.filename || 'PDF')}${pages}`;
            } else if (data.input_type === 'image') {
                resultSourceBadge.innerHTML = `<i class="fas fa-image text-primary me-1"></i> Image: ${escapeHtml(data.filename || 'Notes Image')}`;
            } else {
                resultSourceBadge.innerHTML = `<i class="fas fa-file-alt text-secondary me-1"></i> Theory Notes`;
            }
        }

        if (flashcardsList && Array.isArray(data.flashcards)) {
            flashcardsList.innerHTML = '';

            data.flashcards.forEach((card, index) => {
                const rawQ = card.question || card.Question || card.front || card.Front || card.term || card.prompt || '';
                const rawA = card.answer || card.Answer || card.back || card.Back || card.definition || card.explanation || '';
                const rawDiff = card.difficulty || card.Difficulty || 'Medium';

                const cardQuestion = escapeHtml(rawQ);
                const cardAnswer = escapeHtml(rawA);
                const cardDifficulty = escapeHtml(rawDiff);

                let badgeClass = 'bg-primary';
                if (cardDifficulty.toLowerCase() === 'easy') badgeClass = 'bg-success';
                else if (cardDifficulty.toLowerCase() === 'hard') badgeClass = 'bg-danger';

                const cardHTML = `
                    <div class="col-md-6 flashcard-container perspective-1000 mb-4" style="height: 260px; cursor: pointer;">
                        <div class="flashcard shadow-sm rounded-4 h-100 w-100 position-relative transition-transform duration-500 transform-style-preserve-3d" tabindex="0" role="region" aria-label="Flashcard ${index + 1}, click to flip">
                            <!-- Front -->
                            <div class="flashcard-front bg-white rounded-4 p-4 position-absolute top-0 start-0 w-100 h-100 backface-hidden d-flex flex-column border">
                                <div class="d-flex justify-content-between align-items-center mb-2">
                                    <span class="badge bg-secondary">Q${index + 1}</span>
                                    <span class="badge ${badgeClass}">${cardDifficulty}</span>
                                </div>
                                <div class="flex-grow-1 overflow-auto pe-1 my-1">
                                    <h6 class="fw-bold mb-0 text-dark">${cardQuestion}</h6>
                                </div>
                                <div class="mt-auto text-muted small text-center pt-2 border-top">
                                    <i class="fas fa-hand-pointer me-1"></i> Tap to flip to answer
                                </div>
                            </div>
                            <!-- Back -->
                            <div class="flashcard-back bg-primary text-white rounded-4 p-4 position-absolute top-0 start-0 w-100 h-100 backface-hidden d-flex flex-column transform-rotateY-180">
                                <div class="d-flex justify-content-between align-items-center mb-2 border-bottom border-white-50 pb-2">
                                    <span class="badge bg-light text-primary fw-bold">Answer</span>
                                    <span class="badge ${badgeClass}">${cardDifficulty}</span>
                                </div>
                                <div class="flex-grow-1 overflow-auto pe-1 my-1">
                                    <p class="mb-0 text-white" style="white-space: pre-wrap;">${cardAnswer}</p>
                                </div>
                                <div class="mt-auto text-white-50 small text-center pt-2 border-top border-white-50">
                                    <i class="fas fa-redo me-1"></i> Tap to return to question
                                </div>
                            </div>
                        </div>
                    </div>
                `;
                flashcardsList.insertAdjacentHTML('beforeend', cardHTML);
            });
        }
    }

    // Note: 3D Flashcard flipping interaction is powered by unified global event delegation in main.js

    // --- 7. Save Deck to Database ---
    if (saveDeckBtn) {
        saveDeckBtn.addEventListener('click', async () => {
            if (!generatedCards || generatedCards.length === 0) return;

            saveDeckBtn.disabled = true;
            saveDeckBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving Deck...';

            try {
                const response = await fetch('/api/save_deck', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        topic: currentTopic,
                        subject: currentSubject,
                        text: currentSourceText,
                        difficulty: currentDifficulty,
                        flashcards: generatedCards
                    })
                });

                const data = await response.json();

                if (response.ok && data.success) {
                    window.location.href = `/deck/${data.deck_id}`;
                } else {
                    throw new Error(data.error || 'Failed to save deck');
                }
            } catch (error) {
                alert('Error saving deck: ' + error.message);
                saveDeckBtn.disabled = false;
                saveDeckBtn.innerHTML = '<i class="fas fa-save me-2"></i>Save Deck';
            }
        });
    }
});
