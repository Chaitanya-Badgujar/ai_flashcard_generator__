// static/js/quiz.js - Real-Time Online Multiplayer Quiz Battle Client

document.addEventListener('DOMContentLoaded', () => {
    const quizApp = document.getElementById('quizBattleApp');
    if (!quizApp) return;

    // UI Panels
    const lobbyPanel = document.getElementById('lobbyPanel');
    const waitingPanel = document.getElementById('waitingPanel');
    const roomLobbyPanel = document.getElementById('roomLobbyPanel');
    const arenaPanel = document.getElementById('arenaPanel');
    const resultPanel = document.getElementById('resultPanel');

    // Lobby Inputs & Buttons
    const customNameInput = document.getElementById('customNameInput');
    const quickMatchBtn = document.getElementById('quickMatchBtn');
    const cancelQuickBtn = document.getElementById('cancelQuickBtn');
    const createRoomBtn = document.getElementById('createRoomBtn');
    const joinRoomBtn = document.getElementById('joinRoomBtn');
    const roomCodeInput = document.getElementById('roomCodeInput');
    const roomCodeFeedback = document.getElementById('roomCodeFeedback');
    const leaveRoomLobbyBtn = document.getElementById('leaveRoomLobbyBtn');
    const readyBtn = document.getElementById('readyBtn');
    const copyRoomCodeBtn = document.getElementById('copyRoomCodeBtn');

    // Alert & Status Elements
    const lobbyAlertContainer = document.getElementById('lobbyAlertContainer');
    const lobbyAlert = document.getElementById('lobbyAlert');
    const lobbyAlertText = document.getElementById('lobbyAlertText');
    const lobbyAlertClose = document.getElementById('lobbyAlertClose');
    const socketStatusBadge = document.getElementById('socketStatusBadge');

    // Arena Elements
    const p1NameElem = document.getElementById('arenaP1Name');
    const p1AvatarElem = document.getElementById('arenaP1Avatar');
    const p1ScoreElem = document.getElementById('arenaP1Score');
    const p2NameElem = document.getElementById('arenaP2Name');
    const p2AvatarElem = document.getElementById('arenaP2Avatar');
    const p2ScoreElem = document.getElementById('arenaP2Score');
    const qNumElem = document.getElementById('arenaQuestionNum');
    const qTotalElem = document.getElementById('arenaTotalQuestions');
    const qCategoryElem = document.getElementById('arenaCategory');
    const qDifficultyElem = document.getElementById('arenaDifficulty');
    const qTextElem = document.getElementById('arenaQuestionText');
    const optionsContainer = document.getElementById('arenaOptionsContainer');
    const timerElem = document.getElementById('arenaTimer');
    const countdownOverlay = document.getElementById('countdownOverlay');
    const countdownText = document.getElementById('countdownText');
    const waitingNotice = document.getElementById('waitingOpponentNotice');
    const explanationBox = document.getElementById('questionExplanationBox');

    // Result Elements
    const resultBanner = document.getElementById('resultBanner');
    const resultTitle = document.getElementById('resultTitle');
    const resultSubtitle = document.getElementById('resultSubtitle');
    const myResultName = document.getElementById('myResultName');
    const myResultCorrect = document.getElementById('myResultCorrect');
    const myResultTime = document.getElementById('myResultTime');
    const myResultAccuracy = document.getElementById('myResultAccuracy');
    const oppResultName = document.getElementById('oppResultName');
    const oppResultCorrect = document.getElementById('oppResultCorrect');
    const oppResultTime = document.getElementById('oppResultTime');
    const oppResultAccuracy = document.getElementById('oppResultAccuracy');
    const reviewListContainer = document.getElementById('reviewQuestionsList');
    const playAgainBtn = document.getElementById('playAgainBtn');

    // State Variables
    let currentRoomCode = null;
    let mySlot = null; // 'player_1' or 'player_2'
    let myName = quizApp.dataset.userName || localStorage.getItem('quiz_guest_name') || 'Player';
    let currentQuestionIndex = 0;
    let timerInterval = null;
    let timeRemaining = 20;
    let hasAnsweredCurrent = false;

    // Cache original button innerHTML for loading state restoration
    const btnOriginalHTML = {
        quickMatch: quickMatchBtn ? quickMatchBtn.innerHTML : '',
        createRoom: createRoomBtn ? createRoomBtn.innerHTML : '',
        joinRoom: joinRoomBtn ? joinRoomBtn.innerHTML : ''
    };

    // Alert Helpers
    function showLobbyAlert(message, type = 'danger') {
        if (!lobbyAlertContainer || !lobbyAlertText) return;
        lobbyAlertText.textContent = message;
        if (lobbyAlert) {
            lobbyAlert.className = `alert alert-${type} alert-dismissible fade show rounded-4 shadow-sm mb-0 d-flex align-items-center`;
        }
        lobbyAlertContainer.classList.remove('d-none');
    }

    function hideLobbyAlert() {
        if (lobbyAlertContainer) {
            lobbyAlertContainer.classList.add('d-none');
        }
    }

    if (lobbyAlertClose) {
        lobbyAlertClose.addEventListener('click', hideLobbyAlert);
    }

    // Name input setup
    if (customNameInput) {
        customNameInput.value = myName;
        customNameInput.addEventListener('input', () => {
            const trimmed = customNameInput.value.trim();
            if (trimmed) {
                myName = trimmed;
                localStorage.setItem('quiz_guest_name', myName);
            }
        });
    }

    // Panel Switcher
    function showPanel(panelToShow) {
        [lobbyPanel, waitingPanel, roomLobbyPanel, arenaPanel, resultPanel].forEach(panel => {
            if (panel) panel.classList.add('d-none');
        });
        if (panelToShow) {
            panelToShow.classList.remove('d-none');
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }
    }

    // Connection Status Indicator
    function updateConnectionStatus(connected, message = null) {
        if (!socketStatusBadge) return;
        if (connected) {
            socketStatusBadge.className = 'badge bg-success bg-opacity-25 text-success border border-success-subtle rounded-pill px-3 py-1';
            socketStatusBadge.innerHTML = '<i class="fas fa-circle text-success me-1"></i> Connected';
        } else {
            socketStatusBadge.className = 'badge bg-warning bg-opacity-25 text-dark border border-warning-subtle rounded-pill px-3 py-1';
            socketStatusBadge.innerHTML = `<i class="fas fa-circle-notch fa-spin me-1"></i> ${message || 'Connecting...'}`;
        }
    }

    // Safe Socket.IO Initialization
    if (typeof io === 'undefined') {
        updateConnectionStatus(false, 'Library Offline');
        showLobbyAlert('The multiplayer real-time client is currently loading or unavailable. Please reload the page.', 'warning');
        return;
    }

    let socket;
    try {
        socket = io({
            reconnectionAttempts: 10,
            reconnectionDelay: 1000,
            timeout: 10000
        });
    } catch (err) {
        console.error('Socket.IO init error:', err);
        updateConnectionStatus(false, 'Connection Error');
        showLobbyAlert('Could not establish a connection to the multiplayer game server.', 'danger');
        return;
    }

    socket.on('connect', () => {
        updateConnectionStatus(true);
        hideLobbyAlert();
    });

    socket.on('disconnect', () => {
        updateConnectionStatus(false, 'Disconnected');
    });

    socket.on('connect_error', () => {
        updateConnectionStatus(false, 'Server Offline');
    });

    socket.on('reconnect', () => {
        updateConnectionStatus(true);
        hideLobbyAlert();
    });

    // Helper: Validate Player Name
    function getValidatedName() {
        const val = customNameInput ? customNameInput.value.trim() : '';
        const name = val || myName || 'Player';
        return name.slice(0, 25);
    }

    // Helper: Reset Button Loading States
    function resetButtonStates() {
        if (quickMatchBtn) {
            quickMatchBtn.disabled = false;
            quickMatchBtn.innerHTML = btnOriginalHTML.quickMatch;
        }
        if (createRoomBtn) {
            createRoomBtn.disabled = false;
            createRoomBtn.innerHTML = btnOriginalHTML.createRoom;
        }
        if (joinRoomBtn) {
            joinRoomBtn.disabled = false;
            joinRoomBtn.innerHTML = btnOriginalHTML.joinRoom;
        }
    }

    // --- BUTTON ACTIONS ---

    // 1. Play Online / Quick Match
    if (quickMatchBtn) {
        quickMatchBtn.addEventListener('click', () => {
            hideLobbyAlert();
            if (!socket.connected) {
                showLobbyAlert('Connecting to quiz server... Please wait a moment and try again.', 'warning');
                return;
            }

            const name = getValidatedName();
            if (!name) {
                showLobbyAlert('Please enter a valid battle name before joining.', 'warning');
                return;
            }

            // Visual loading state
            quickMatchBtn.disabled = true;
            quickMatchBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Joining Queue...';

            socket.emit('quick_match_queue', { custom_name: name });
        });
    }

    // Quick Match Cancel Button
    if (cancelQuickBtn) {
        cancelQuickBtn.addEventListener('click', () => {
            socket.emit('cancel_quick_match');
            resetButtonStates();
            showPanel(lobbyPanel);
        });
    }

    // 2. Create Room
    if (createRoomBtn) {
        createRoomBtn.addEventListener('click', () => {
            hideLobbyAlert();
            if (!socket.connected) {
                showLobbyAlert('Connecting to quiz server... Please wait a moment and try again.', 'warning');
                return;
            }

            const name = getValidatedName();
            if (!name) {
                showLobbyAlert('Please enter a valid battle name.', 'warning');
                return;
            }

            const numQ = document.getElementById('roomQuestionsSelect')?.value || 10;
            const cat = document.getElementById('roomCategorySelect')?.value || 'Mixed';

            // Visual loading state
            createRoomBtn.disabled = true;
            createRoomBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Creating Room...';

            socket.emit('create_private_room', {
                custom_name: name,
                num_questions: parseInt(numQ, 10),
                category: cat
            });
        });
    }

    // 3. Join Room
    if (joinRoomBtn) {
        joinRoomBtn.addEventListener('click', () => {
            hideLobbyAlert();
            if (roomCodeFeedback) roomCodeFeedback.classList.add('d-none');
            if (roomCodeInput) roomCodeInput.classList.remove('is-invalid');

            const code = (roomCodeInput ? roomCodeInput.value.trim().toUpperCase() : '');
            if (!code) {
                if (roomCodeFeedback) {
                    roomCodeFeedback.textContent = 'Please enter a room code (e.g. BATTLE-1234)';
                    roomCodeFeedback.classList.remove('d-none');
                }
                if (roomCodeInput) {
                    roomCodeInput.classList.add('is-invalid');
                    roomCodeInput.focus();
                }
                return;
            }

            if (!socket.connected) {
                showLobbyAlert('Connecting to quiz server... Please wait a moment and try again.', 'warning');
                return;
            }

            const name = getValidatedName();

            // Visual loading state
            joinRoomBtn.disabled = true;
            joinRoomBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Joining...';

            socket.emit('join_private_room', {
                room_code: code,
                custom_name: name
            });
        });
    }

    // Room Code Input: uppercase on input & Enter key trigger
    if (roomCodeInput) {
        roomCodeInput.addEventListener('input', () => {
            roomCodeInput.value = roomCodeInput.value.toUpperCase();
            roomCodeInput.classList.remove('is-invalid');
            if (roomCodeFeedback) roomCodeFeedback.classList.add('d-none');
        });

        roomCodeInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                if (joinRoomBtn) joinRoomBtn.click();
            }
        });
    }

    // Copy Room Code Button
    if (copyRoomCodeBtn) {
        copyRoomCodeBtn.addEventListener('click', () => {
            const code = document.getElementById('displayRoomCode')?.textContent;
            if (code) {
                if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(code).then(() => {
                        copyRoomCodeBtn.innerHTML = '<i class="fas fa-check text-success me-1"></i> Copied!';
                        setTimeout(() => { copyRoomCodeBtn.innerHTML = '<i class="fas fa-copy me-1"></i> Copy'; }, 2000);
                    }).catch(() => fallbackCopy(code));
                } else {
                    fallbackCopy(code);
                }
            }
        });
    }

    function fallbackCopy(text) {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        try {
            document.execCommand('copy');
            copyRoomCodeBtn.innerHTML = '<i class="fas fa-check text-success me-1"></i> Copied!';
            setTimeout(() => { copyRoomCodeBtn.innerHTML = '<i class="fas fa-copy me-1"></i> Copy'; }, 2000);
        } catch (e) {
            console.error('Copy failed', e);
        }
        document.body.removeChild(ta);
    }

    // Ready Button
    if (readyBtn) {
        readyBtn.addEventListener('click', () => {
            readyBtn.disabled = true;
            readyBtn.innerHTML = '<i class="fas fa-check-circle me-2"></i>You are Ready!';
            readyBtn.className = 'btn btn-success rounded-pill px-5 fw-bold shadow-sm';
            socket.emit('player_ready', { room_code: currentRoomCode });
        });
    }

    // Leave Room Button
    if (leaveRoomLobbyBtn) {
        leaveRoomLobbyBtn.addEventListener('click', () => {
            if (currentRoomCode) {
                socket.emit('leave_match', { room_code: currentRoomCode });
            }
            currentRoomCode = null;
            mySlot = null;
            resetButtonStates();
            showPanel(lobbyPanel);
        });
    }

    // Play Again Button (from results)
    if (playAgainBtn) {
        playAgainBtn.addEventListener('click', () => {
            currentRoomCode = null;
            mySlot = null;
            resetButtonStates();
            showPanel(lobbyPanel);
        });
    }

    // --- SOCKET.IO INCOMING EVENTS ---

    // 1. Queue Status Events
    socket.on('queue_waiting', () => {
        resetButtonStates();
        showPanel(waitingPanel);
    });

    socket.on('queue_cancelled', () => {
        resetButtonStates();
        showPanel(lobbyPanel);
    });

    socket.on('quick_match_error', (data) => {
        resetButtonStates();
        showPanel(lobbyPanel);
        showLobbyAlert(data.message || 'Matchmaking encountered an error.', 'danger');
    });

    // 2. Room Created (Host)
    socket.on('room_created', (data) => {
        resetButtonStates();
        currentRoomCode = data.room_code;
        mySlot = data.your_slot || 'player_1';
        setupRoomLobby(data);
        showPanel(roomLobbyPanel);
    });

    socket.on('room_create_error', (data) => {
        resetButtonStates();
        showLobbyAlert(data.message || 'Could not create private battle room.', 'danger');
    });

    // 3. Quick Match Found (Both Players Matched)
    socket.on('quick_match_found', (data) => {
        resetButtonStates();
        currentRoomCode = data.room_code;
        if (data.your_slot) {
            mySlot = data.your_slot;
        } else if (data.player_1 && socket.id === data.player_1.sid) {
            mySlot = 'player_1';
        } else {
            mySlot = 'player_2';
        }
        setupRoomLobby(data);
        showPanel(roomLobbyPanel);
    });

    // 4. Private Room Joined / Lobby Updated
    socket.on('match_lobby_update', (data) => {
        resetButtonStates();
        currentRoomCode = data.room_code;
        if (data.your_slot) {
            mySlot = data.your_slot;
        } else if (!mySlot) {
            mySlot = (socket.id === data.player_1.sid) ? 'player_1' : 'player_2';
        }
        setupRoomLobby(data);
        showPanel(roomLobbyPanel);
    });

    socket.on('join_error', (data) => {
        resetButtonStates();
        const msg = data.message || 'Failed to join room. Please check the room code.';
        if (roomCodeFeedback) {
            roomCodeFeedback.textContent = msg;
            roomCodeFeedback.classList.remove('d-none');
        }
        if (roomCodeInput) {
            roomCodeInput.classList.add('is-invalid');
            roomCodeInput.focus();
        }
        showLobbyAlert(msg, 'danger');
    });

    // Setup Room Lobby UI
    function setupRoomLobby(data) {
        const displayCodeElem = document.getElementById('displayRoomCode');
        if (displayCodeElem) displayCodeElem.textContent = data.room_code;

        const detailsElem = document.getElementById('lobbyMatchDetails');
        if (detailsElem) {
            detailsElem.textContent = `${data.num_questions} Questions • ${data.category || 'Mixed Tech'}`;
        }

        // Reset ready button appearance
        if (readyBtn) {
            readyBtn.className = 'btn btn-primary rounded-pill px-5 fw-bold shadow-sm';
            readyBtn.innerHTML = '<i class="fas fa-check me-2"></i>I am Ready!';
        }

        // Reset ready badges
        const p1Badge = document.getElementById('p1ReadyBadge');
        const p2Badge = document.getElementById('p2ReadyBadge');
        if (p1Badge) { p1Badge.className = 'badge bg-secondary'; p1Badge.textContent = 'NOT READY'; }
        if (p2Badge) { p2Badge.className = 'badge bg-secondary'; p2Badge.textContent = 'NOT READY'; }

        // Player 1 Details
        const p1 = data.player_1;
        if (p1) {
            const p1NameElem = document.getElementById('lobbyP1Name');
            const p1AvatarElem = document.getElementById('lobbyP1Avatar');
            if (p1NameElem) p1NameElem.textContent = p1.name + (mySlot === 'player_1' ? ' (You)' : '');
            if (p1AvatarElem) p1AvatarElem.textContent = p1.avatar || 'P1';
            if (p1.is_ready && p1Badge) {
                p1Badge.className = 'badge bg-success';
                p1Badge.textContent = 'READY';
            }
        }

        // Player 2 Details
        const p2 = data.player_2;
        const p2Box = document.getElementById('lobbyP2Box');
        const p2Waiting = document.getElementById('lobbyP2Waiting');

        if (p2) {
            if (p2Box) p2Box.classList.remove('d-none');
            if (p2Waiting) p2Waiting.classList.add('d-none');
            const p2NameElem = document.getElementById('lobbyP2Name');
            const p2AvatarElem = document.getElementById('lobbyP2Avatar');
            if (p2NameElem) p2NameElem.textContent = p2.name + (mySlot === 'player_2' ? ' (You)' : '');
            if (p2AvatarElem) p2AvatarElem.textContent = p2.avatar || 'P2';
            if (p2.is_ready && p2Badge) {
                p2Badge.className = 'badge bg-success';
                p2Badge.textContent = 'READY';
            }
            if (readyBtn) readyBtn.disabled = false;
        } else {
            if (p2Box) p2Box.classList.add('d-none');
            if (p2Waiting) p2Waiting.classList.remove('d-none');
            if (readyBtn) readyBtn.disabled = true; // Wait for opponent
        }
    }

    // 5. Player Ready State
    socket.on('player_ready_state', (data) => {
        const badge = document.getElementById(data.slot === 'player_1' ? 'p1ReadyBadge' : 'p2ReadyBadge');
        if (badge) {
            badge.className = 'badge bg-success';
            badge.textContent = 'READY';
        }
    });

    // 6. Countdown Tick (3, 2, 1, GO!)
    socket.on('countdown_tick', (data) => {
        showPanel(arenaPanel);
        if (countdownOverlay) {
            countdownOverlay.classList.remove('d-none');
            countdownText.textContent = data.count > 0 ? data.count : 'GO!';
        }
    });

    // 7. Round Start (Question 1)
    socket.on('round_start', (data) => {
        if (countdownOverlay) countdownOverlay.classList.add('d-none');
        renderQuestion(data.question);
        updateScoreBoard(data.player_1_score || 0, data.player_2_score || 0);
    });

    // 8. Next Question
    socket.on('next_question', (data) => {
        renderQuestion(data.question);
    });

    // Render Question in Arena
    function renderQuestion(q) {
        hasAnsweredCurrent = false;
        currentQuestionIndex = q.question_number - 1;

        if (waitingNotice) waitingNotice.classList.add('d-none');
        if (explanationBox) explanationBox.classList.add('d-none');

        if (qNumElem) qNumElem.textContent = q.question_number;
        if (qTotalElem) qTotalElem.textContent = q.total_questions;
        if (qCategoryElem) qCategoryElem.textContent = q.category;
        if (qDifficultyElem) {
            qDifficultyElem.textContent = q.difficulty;
            qDifficultyElem.className = 'badge border ';
            if (q.difficulty === 'Easy') qDifficultyElem.className += 'bg-success text-white';
            else if (q.difficulty === 'Hard') qDifficultyElem.className += 'bg-danger text-white';
            else qDifficultyElem.className += 'bg-warning text-dark';
        }
        if (qTextElem) qTextElem.textContent = q.question_text;

        // Render options A, B, C, D
        if (optionsContainer) {
            optionsContainer.innerHTML = '';
            for (const [key, text] of Object.entries(q.options)) {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'quiz-option-btn';
                btn.dataset.option = key;
                btn.innerHTML = `
                    <span class="option-letter-badge">${key}</span>
                    <span class="option-text">${text}</span>
                `;
                btn.addEventListener('click', () => submitAnswer(key, btn));
                optionsContainer.appendChild(btn);
            }
        }

        // Start 20s authoritative question timer
        startQuestionTimer(q.time_limit || 20);
    }

    function startQuestionTimer(seconds) {
        clearInterval(timerInterval);
        timeRemaining = seconds;
        updateTimerDisplay();

        timerInterval = setInterval(() => {
            timeRemaining--;
            updateTimerDisplay();

            if (timeRemaining <= 0) {
                clearInterval(timerInterval);
                if (!hasAnsweredCurrent) {
                    disableOptions();
                    socket.emit('time_expired', {
                        room_code: currentRoomCode,
                        question_index: currentQuestionIndex
                    });
                }
            }
        }, 1000);
    }

    function updateTimerDisplay() {
        if (!timerElem) return;
        timerElem.textContent = timeRemaining;
        if (timeRemaining <= 5) {
            timerElem.classList.add('urgent');
        } else {
            timerElem.classList.remove('urgent');
        }
    }

    function submitAnswer(selectedOption, clickedBtn) {
        if (hasAnsweredCurrent) return;
        hasAnsweredCurrent = true;
        clearInterval(timerInterval);

        clickedBtn.classList.add('selected');
        disableOptions();

        socket.emit('submit_answer', {
            room_code: currentRoomCode,
            question_index: currentQuestionIndex,
            selected_option: selectedOption
        });
    }

    function disableOptions() {
        if (!optionsContainer) return;
        optionsContainer.querySelectorAll('.quiz-option-btn').forEach(btn => {
            btn.disabled = true;
        });
    }

    // 9. Answer Feedback
    socket.on('answer_feedback', (data) => {
        if (optionsContainer) {
            optionsContainer.querySelectorAll('.quiz-option-btn').forEach(btn => {
                if (btn.dataset.option === data.correct_option) {
                    btn.classList.add('correct');
                } else if (btn.classList.contains('selected') && !data.is_correct) {
                    btn.classList.add('incorrect');
                }
            });
        }

        if (explanationBox && data.explanation) {
            explanationBox.classList.remove('d-none');
            const expText = document.getElementById('explanationText');
            if (expText) expText.textContent = data.explanation;
        }

        if (waitingNotice && data.waiting_for_opponent) {
            waitingNotice.classList.remove('d-none');
            waitingNotice.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Waiting for opponent to answer...';
        }

        if (mySlot === 'player_1') {
            if (p1ScoreElem) p1ScoreElem.textContent = `${data.score} pts`;
        } else {
            if (p2ScoreElem) p2ScoreElem.textContent = `${data.score} pts`;
        }
    });

    // 10. Opponent Action
    socket.on('opponent_action', (data) => {
        if (data.slot === 'player_1') {
            if (p1ScoreElem) p1ScoreElem.textContent = `${data.score} pts`;
        } else {
            if (p2ScoreElem) p2ScoreElem.textContent = `${data.score} pts`;
        }
    });

    // 11. Both Answered Transition
    socket.on('both_answered_transition', () => {
        if (waitingNotice) {
            waitingNotice.classList.remove('d-none');
            waitingNotice.innerHTML = '<i class="fas fa-check-double text-success me-2"></i>Both answered! Next question incoming...';
        }
    });

    function updateScoreBoard(p1Score, p2Score) {
        if (p1ScoreElem) p1ScoreElem.textContent = `${p1Score} pts`;
        if (p2ScoreElem) p2ScoreElem.textContent = `${p2Score} pts`;
    }

    // 12. Match Finished & Results
    socket.on('match_finished', (data) => {
        clearInterval(timerInterval);
        showPanel(resultPanel);
        renderMatchResults(data);
    });

    function renderMatchResults(data) {
        const isP1 = (mySlot === 'player_1');
        const me = isP1 ? data.player_1 : data.player_2;
        const opp = isP1 ? data.player_2 : data.player_1;
        const isWinner = (data.winner_slot === mySlot);
        const isDraw = (data.winner_slot === 'draw');

        if (resultBanner) {
            if (isDraw) {
                resultBanner.className = 'battle-result-banner draw mb-4';
                resultTitle.innerHTML = '<i class="fas fa-handshake fa-2x mb-2 d-block"></i>Match Draw!';
                resultSubtitle.textContent = `Both players tied with ${me.correct} correct answers and equal time!`;
            } else if (isWinner) {
                resultBanner.className = 'battle-result-banner victory mb-4';
                resultTitle.innerHTML = '<i class="fas fa-trophy fa-2x mb-2 d-block"></i>Victory!';
                if (me.correct > opp.correct) {
                    resultSubtitle.textContent = `You won by ${me.correct} correct answers against ${opp.correct}!`;
                } else {
                    resultSubtitle.textContent = `Tie-breaker! Tied at ${me.correct} correct, won by faster time (${me.total_time}s vs ${opp.total_time}s)!`;
                }
            } else {
                resultBanner.className = 'battle-result-banner defeat mb-4';
                resultTitle.innerHTML = '<i class="fas fa-medal fa-2x mb-2 d-block"></i>Defeat';
                if (opp.correct > me.correct) {
                    resultSubtitle.textContent = `Opponent scored ${opp.correct} correct against your ${me.correct}. Good effort!`;
                } else {
                    resultSubtitle.textContent = `Tied at ${me.correct} correct, but opponent had faster time (${opp.total_time}s vs ${me.total_time}s).`;
                }
            }
        }

        if (myResultName) myResultName.textContent = me.name + ' (You)';
        if (myResultCorrect) myResultCorrect.textContent = `${me.correct} / ${data.total_questions}`;
        if (myResultTime) myResultTime.textContent = `${me.total_time}s`;
        if (myResultAccuracy) myResultAccuracy.textContent = `${me.accuracy}%`;

        if (oppResultName) oppResultName.textContent = opp.name;
        if (oppResultCorrect) oppResultCorrect.textContent = `${opp.correct} / ${data.total_questions}`;
        if (oppResultTime) oppResultTime.textContent = `${opp.total_time}s`;
        if (oppResultAccuracy) oppResultAccuracy.textContent = `${opp.accuracy}%`;

        // Render question-by-question review
        if (reviewListContainer && data.review) {
            reviewListContainer.innerHTML = '';
            data.review.forEach(item => {
                const myAns = isP1 ? item.player1 : item.player2;
                const oppAns = isP1 ? item.player2 : item.player1;

                const card = document.createElement('div');
                card.className = `review-question-card ${myAns.is_correct ? 'p1-correct' : 'p1-incorrect'}`;
                card.innerHTML = `
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <span class="badge bg-secondary">Q${item.question_number}</span>
                        <span class="badge bg-light text-muted border">${item.category}</span>
                    </div>
                    <h6 class="fw-bold text-dark mb-2">${item.question_text}</h6>
                    <div class="row g-2 mb-2 small">
                        <div class="col-sm-6">
                            <div class="p-2 rounded ${myAns.is_correct ? 'bg-success bg-opacity-10 text-success' : 'bg-danger bg-opacity-10 text-danger'}">
                                <strong>Your Answer:</strong> ${myAns.selected ? `${myAns.selected}. ${item.options[myAns.selected] || ''}` : 'Unanswered (Timed out)'}
                                <small class="d-block text-muted">${myAns.time_taken}s</small>
                            </div>
                        </div>
                        <div class="col-sm-6">
                            <div class="p-2 rounded ${oppAns.is_correct ? 'bg-success bg-opacity-10 text-success' : 'bg-danger bg-opacity-10 text-danger'}">
                                <strong>Opponent:</strong> ${oppAns.selected ? `${oppAns.selected}. ${item.options[oppAns.selected] || ''}` : 'Unanswered (Timed out)'}
                                <small class="d-block text-muted">${oppAns.time_taken}s</small>
                            </div>
                        </div>
                    </div>
                    <div class="small p-2 bg-light rounded text-muted">
                        <strong class="text-success"><i class="fas fa-check-circle me-1"></i>Correct: Option ${item.correct_option}</strong> - ${item.options[item.correct_option]}
                        ${item.explanation ? `<div class="mt-1">${item.explanation}</div>` : ''}
                    </div>
                `;
                reviewListContainer.appendChild(card);
            });
        }
    }

    // 13. Player Left
    socket.on('player_left', (data) => {
        showLobbyAlert(data.message || 'Opponent has disconnected or left the match.', 'warning');
    });
});
