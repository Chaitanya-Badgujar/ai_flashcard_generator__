// main.js - Core functionality for study mode

document.addEventListener('DOMContentLoaded', () => {
    
    // ----- Study Mode Logic -----
    if (window.deckData && document.getElementById('studyInterface')) {
        let cards = [...window.deckData];
        let currentIndex = 0;
        let knownCount = 0;
        let practiceCount = 0;
        let isFlipped = false;
        
        const cardElement = document.getElementById('activeCard');
        const qText = document.getElementById('cardQuestion');
        const aText = document.getElementById('cardAnswer');
        const diffText = document.getElementById('cardDifficulty');
        const progressText = document.getElementById('progressText');
        const progressBar = document.getElementById('progressBar');
        const controls = document.getElementById('studyControls');
        
        const btnKnown = document.getElementById('btnKnown');
        const btnPractice = document.getElementById('btnPractice');
        const shuffleBtn = document.getElementById('shuffleBtn');
        const restartBtn = document.getElementById('restartBtn');
        const studyAgainBtn = document.getElementById('studyAgainBtn');
        
        function updateCardDisplay() {
            if (currentIndex >= cards.length) {
                showCompletionScreen();
                return;
            }
            
            const card = cards[currentIndex];
            qText.textContent = card.question;
            aText.textContent = card.answer;
            diffText.textContent = card.difficulty || 'Medium';
            
            // Set difficulty badge color
            diffText.className = 'badge';
            if (card.difficulty === 'Easy') diffText.classList.add('bg-success');
            else if (card.difficulty === 'Hard') diffText.classList.add('bg-danger');
            else diffText.classList.add('bg-primary');
            
            progressText.textContent = `Card ${currentIndex + 1} of ${cards.length}`;
            progressBar.style.width = `${((currentIndex) / cards.length) * 100}%`;
            
            // Reset state
            isFlipped = false;
            cardElement.classList.remove('flipped');
            controls.classList.remove('opacity-100');
            controls.classList.add('opacity-0');
        }
        
        function flipCard() {
            isFlipped = !isFlipped;
            cardElement.classList.toggle('flipped');
            
            if (isFlipped) {
                controls.classList.remove('opacity-0');
                controls.classList.add('opacity-100');
            }
        }
        
        function nextCard(known) {
            if (known) { knownCount++; } 
            else { practiceCount++; }
            
            currentIndex++;
            updateCardDisplay();
        }
        
        function showCompletionScreen() {
            document.getElementById('activeCard').parentElement.classList.add('d-none');
            document.getElementById('studyControls').classList.add('d-none');
            document.querySelector('.progress').classList.add('d-none');
            progressText.parentElement.classList.add('d-none');
            
            document.getElementById('completionScreen').classList.remove('d-none');
            document.getElementById('finalKnown').textContent = knownCount;
            document.getElementById('finalPractice').textContent = practiceCount;
            
            saveStudySession();
        }
        
        function saveStudySession() {
            const container = document.querySelector('.study-container');
            if(!container) return;
            
            const deckId = container.dataset.deckId;
            
            fetch('/api/study_session', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    deck_id: parseInt(deckId),
                    cards_studied: cards.length,
                    known_count: knownCount,
                    need_practice_count: practiceCount
                })
            }).catch(console.error);
        }
        
        function restartSession() {
            currentIndex = 0;
            knownCount = 0;
            practiceCount = 0;
            
            document.getElementById('activeCard').parentElement.classList.remove('d-none');
            document.getElementById('studyControls').classList.remove('d-none');
            document.querySelector('.progress').classList.remove('d-none');
            progressText.parentElement.classList.remove('d-none');
            
            document.getElementById('completionScreen').classList.add('d-none');
            updateCardDisplay();
        }
        
        // Event Listeners
        if(cardElement) {
            cardElement.addEventListener('click', flipCard);
        }
        
        if(btnKnown) btnKnown.addEventListener('click', (e) => { e.stopPropagation(); nextCard(true); });
        if(btnPractice) btnPractice.addEventListener('click', (e) => { e.stopPropagation(); nextCard(false); });
        
        if(shuffleBtn) {
            shuffleBtn.addEventListener('click', () => {
                cards.sort(() => Math.random() - 0.5);
                currentIndex = 0;
                knownCount = 0;
                practiceCount = 0;
                updateCardDisplay();
            });
        }
        
        if(restartBtn) restartBtn.addEventListener('click', restartSession);
        if(studyAgainBtn) studyAgainBtn.addEventListener('click', restartSession);
        
        // Keyboard support
        document.addEventListener('keydown', (e) => {
            if (currentIndex >= cards.length) return;
            
            if (e.code === 'Space' || e.code === 'ArrowUp' || e.code === 'ArrowDown') {
                e.preventDefault();
                flipCard();
            } else if (isFlipped && e.code === 'ArrowRight') {
                nextCard(true);
            } else if (isFlipped && e.code === 'ArrowLeft') {
                nextCard(false);
            }
        });
        
        // Initialize
        updateCardDisplay();
    }
});

// Generic Global Flashcard Flip Handler (Event Delegation) for non-active cards
document.addEventListener('click', function(e) {
    const container = e.target.closest('.flashcard-container');
    if (container) {
        // Prevent if clicking a button, link, or input inside the flashcard
        if (e.target.closest('button, a, input, select, textarea')) return;
        
        const flashcard = container.querySelector('.flashcard');
        // Do not interfere with the main study activeCard
        if (flashcard && flashcard.id !== 'activeCard') {
            flashcard.classList.toggle('flipped');
        }
    }
});

// Accessible keyboard flip for non-active cards (Enter or Space)
document.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' || e.key === ' ') {
        const container = e.target.closest('.flashcard-container');
        if (container && !e.target.closest('input, textarea, select, button, a')) {
            const flashcard = container.querySelector('.flashcard');
            if (flashcard && flashcard.id !== 'activeCard') {
                e.preventDefault();
                flashcard.classList.toggle('flipped');
            }
        }
    }
});
