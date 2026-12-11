// flashcards.js - Generator logic

document.addEventListener('DOMContentLoaded', () => {
    const generatorForm = document.getElementById('generatorForm');
    
    if (generatorForm) {
        let generatedCards = [];
        let currentTopic = '';
        let currentSubject = '';
        let currentText = '';
        let currentDifficulty = '';
        
        const generateBtn = document.getElementById('generateBtn');
        const previewArea = document.getElementById('previewArea');
        const emptyState = document.getElementById('emptyState');
        const loadingState = document.getElementById('loadingState');
        const resultsState = document.getElementById('resultsState');
        const flashcardsList = document.getElementById('flashcardsList');
        const saveDeckBtn = document.getElementById('saveDeckBtn');
        
        generatorForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const topic = document.getElementById('topic').value.trim();
            const subject = document.getElementById('subject').value.trim();
            const text = document.getElementById('sourceText').value.trim();
            const difficulty = document.getElementById('difficulty').value;
            const numCards = document.getElementById('numCards').value;
            
            if (!topic || !text) {
                alert("Topic and study material are required.");
                return;
            }
            
            // Show loading
            generateBtn.disabled = true;
            generateBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Generating...';
            
            emptyState.classList.add('d-none');
            resultsState.classList.add('d-none');
            loadingState.classList.remove('d-none');
            
            try {
                const response = await fetch('/api/generate', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        topic, subject, text, difficulty, num_cards: numCards
                    })
                });
                
                // Check if we were redirected to login page (session expired)
                if (response.redirected && response.url.includes('/login')) {
                    throw new Error('Your session has expired. Please refresh the page and log in again.');
                }
                
                const contentType = response.headers.get("content-type");
                if (!contentType || !contentType.includes("application/json")) {
                    throw new Error("Server returned an unexpected response. Please refresh the page and make sure you are logged in.");
                }
                
                const data = await response.json();
                
                if (response.ok) {
                    generatedCards = data.flashcards;
                    currentTopic = data.topic;
                    currentSubject = data.subject;
                    currentText = data.text;
                    currentDifficulty = difficulty;
                    
                    displayResults(data.topic, data.flashcards);
                } else {
                    throw new Error(data.error || 'Failed to generate flashcards');
                }
            } catch (error) {
                alert("Error: " + error.message);
                
                // Revert UI
                loadingState.classList.add('d-none');
                emptyState.classList.remove('d-none');
            } finally {
                generateBtn.disabled = false;
                generateBtn.innerHTML = '<span><i class="fas fa-magic me-2"></i>Generate with AI</span>';
            }
        });
        
        function displayResults(topic, cards) {
            loadingState.classList.add('d-none');
            resultsState.classList.remove('d-none');
            
            document.getElementById('resultTopic').textContent = topic;
            document.getElementById('resultCount').textContent = `${cards.length} Cards Generated`;
            
            flashcardsList.innerHTML = '';
            
            cards.forEach((card, index) => {
                let badgeClass = 'bg-primary';
                if (card.difficulty === 'Easy') badgeClass = 'bg-success';
                else if (card.difficulty === 'Hard') badgeClass = 'bg-danger';
                
                const cardHTML = `
                    <div class="col-md-6 flashcard-container perspective-1000 mb-4" style="height: 250px; cursor: pointer;">
                        <div class="flashcard shadow-sm rounded-4 h-100 w-100 position-relative transition-transform duration-500 transform-style-preserve-3d">
                            <!-- Front -->
                            <div class="flashcard-front bg-white rounded-4 p-4 position-absolute top-0 start-0 w-100 h-100 backface-hidden d-flex flex-column border">
                                <div class="d-flex justify-content-between mb-3">
                                    <span class="badge bg-secondary">Q${index + 1}</span>
                                    <span class="badge ${badgeClass}">${card.difficulty || 'Medium'}</span>
                                </div>
                                <h6 class="fw-bold mb-2 text-dark overflow-auto">${card.question}</h6>
                                <div class="mt-auto text-muted small text-center"><i class="fas fa-hand-pointer me-1"></i> Tap to flip</div>
                            </div>
                            <!-- Back -->
                            <div class="flashcard-back bg-primary text-white rounded-4 p-4 position-absolute top-0 start-0 w-100 h-100 backface-hidden d-flex flex-column transform-rotateY-180 overflow-auto">
                                <h6 class="fw-bold mb-3 text-white border-bottom border-white-50 pb-2">Answer:</h6>
                                <p class="mb-0 text-white-50">${card.answer}</p>
                            </div>
                        </div>
                    </div>
                `;
                flashcardsList.insertAdjacentHTML('beforeend', cardHTML);
            });
        }
        
        saveDeckBtn.addEventListener('click', async () => {
            if (generatedCards.length === 0) return;
            
            saveDeckBtn.disabled = true;
            saveDeckBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving...';
            
            try {
                const response = await fetch('/api/save_deck', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        topic: currentTopic,
                        subject: currentSubject,
                        text: currentText,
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
                alert("Error saving deck: " + error.message);
                saveDeckBtn.disabled = false;
                saveDeckBtn.innerHTML = '<i class="fas fa-save me-2"></i>Save Deck';
            }
        });
    }
});
