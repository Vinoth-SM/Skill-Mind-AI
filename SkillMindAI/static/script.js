// --- Global State ---
let currentSkills = [];
let hrQuestions = [];
let currentHRIndex = 0;
let hrAnswers = [];
let techQuestionsData = [];
let faceDetectionInterval = null;
let totalFrames = 0;
let faceDetectedFrames = 0;
let happyFrames = 0;
let neutralFrames = 0;
let proctoringWarnings = 0;
let deviationTimer = 0;
let proctoringTerminationActive = false;
let currentUser = null;
let currentAuthMode = 'login';
let callTimerInterval = null;
let callStartTime = 0;
let codeChallenges = [];
let currentCodeIndex = 0;
let accumulatedCodeScore = 0;

// --- Theme Management ---
function setTheme(theme) {
    // Update body class
    document.body.className = `theme-${theme}`;

    // Update active state in switcher
    document.querySelectorAll('.theme-btn').forEach(btn => {
        btn.classList.toggle('active', btn.title.toLowerCase().includes(theme));
    });

    // Persist choice
    localStorage.setItem('skillmind-theme', theme);
}

// Initialize Theme
(function initTheme() {
    const savedTheme = localStorage.getItem('skillmind-theme') || 'cyber';
    setTheme(savedTheme);
})();

// --- AI Avatar State Management ---
function updateAIAvatarState(state) {
    const hrPanel = document.getElementById('hr-side-panel');
    if (!hrPanel) return;

    hrPanel.classList.remove('speaking', 'listening', 'thinking', 'nodding', 'leaning');
    if (state !== 'idle') {
        hrPanel.classList.add(state);
    }
}

function triggerPhysicalGesture(gesture) {
    const hrPanel = document.getElementById('hr-side-panel');
    if (!hrPanel) return;

    hrPanel.classList.add(gesture);
    setTimeout(() => {
        hrPanel.classList.remove(gesture);
    }, gesture === 'nodding' ? 800 : 2000);
}

// Idle Shifting Logic
setInterval(() => {
    const hrPanel = document.getElementById('hr-side-panel');
    if (hrPanel && !hrPanel.classList.contains('hidden') && !hrPanel.classList.contains('speaking') && !hrPanel.classList.contains('leaning')) {
        if (Math.random() > 0.7) {
            hrPanel.classList.add('shifting');
            setTimeout(() => hrPanel.classList.remove('shifting'), 4000);
        }
    }
}, 10000);

// --- Micro-Animations ---
function addCardEntranceEffect() {
    const cards = document.querySelectorAll('.glass-card:not(.hidden)');
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        setTimeout(() => {
            card.style.transition = 'all 0.6s cubic-bezier(0.16, 1, 0.3, 1)';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });
}

// Speech Recognition
let recognition = null;
let isListening = false;


// --- File Handling ---
function handleFileSelect(input) {
    const label = document.getElementById('upload-label');
    if (input.files && input.files[0]) {
        label.innerHTML = `<span style="color: var(--primary-color)">${input.files[0].name}</span>`;
    }
}

// --- Authentication ---
function toggleAuth(mode) {
    currentAuthMode = mode;
    const container = document.getElementById('auth-toggle-container');
    const nameGroup = document.getElementById('name-group');
    const authBtn = document.getElementById('auth-btn');
    const authDesc = document.getElementById('auth-desc');
    const buttons = container.querySelectorAll('button');

    if (mode === 'register') {
        container.classList.add('registering');
        nameGroup.style.display = 'block';
        authBtn.textContent = 'Create Account';
        authDesc.textContent = 'Register to start your AI interview journey';
        buttons[1].classList.add('active');
        buttons[0].classList.remove('active');
    } else {
        container.classList.remove('registering');
        nameGroup.style.display = 'none';
        authBtn.textContent = 'Login';
        authDesc.textContent = 'Login to start your AI interview journey';
        buttons[0].classList.add('active');
        buttons[1].classList.remove('active');
    }
}

async function handleAuth(event) {
    event.preventDefault();
    const email = document.getElementById('auth-email-input').value;
    const password = document.getElementById('auth-password').value;
    const authNameInput = document.getElementById('auth-name');
    const name = authNameInput ? authNameInput.value : '';
    const btn = document.getElementById('auth-btn');

    btn.disabled = true;
    btn.textContent = currentAuthMode === 'login' ? 'Logging in...' : 'Creating Account...';

    const url = currentAuthMode === 'login' ? '/login' : '/register';
    const payload = currentAuthMode === 'login' ? { email, password } : { email, password, name };

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (response.ok) {
            if (currentAuthMode === 'register') {
                alert("Account created! Please login.");
                toggleAuth('login');
            } else {
                currentUser = { email, name: data.name };
                document.getElementById('out-name').textContent = data.name || "Candidate";
                document.getElementById('dash-user-name').textContent = data.name || "Candidate";

                // Show dashboard instead of direct upload
                fetchAndShowDashboard();
            }
        } else {
            alert(data.message || "Authentication failed");
        }
    } catch (e) {
        console.error(e);
        alert("An error occurred. Check your connection.");
    } finally {
        btn.disabled = false;
        btn.textContent = currentAuthMode === 'login' ? 'Login' : 'Create Account';
    }
}

async function fetchAndShowDashboard() {
    if (!currentUser) return;

    try {
        const response = await fetch('/get_history', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: currentUser.email })
        });
        const data = await response.json();

        if (data.success) {
            renderHistoryList(data.history);
        }
        switchView('view-dashboard');
    } catch (e) {
        console.error("Dashboard error:", e);
        switchView('view-input'); // Fallback to upload
    }
}

function renderHistoryList(history) {
    const container = document.getElementById('history-container');
    container.innerHTML = '';

    if (!history || history.length === 0) {
        container.innerHTML = '<div class="empty-history">No interview attempts yet. Click "+ New Interview" to start!</div>';
        return;
    }

    // Reverse to show newest first
    const reversed = [...history].reverse();
    const count = history.length;

    reversed.forEach((attempt, index) => {
        const attemptIdx = count - index;
        const ordinal = getOrdinal(attemptIdx);

        const card = document.createElement('div');
        card.className = 'attempt-card';

        const statusClass = attempt.status === 'Hired' ? 'status-hired' : 'status-rejected';

        card.innerHTML = `
            <div class="attempt-num">${attemptIdx}${ordinal} Attempt</div>
            <div class="attempt-date">${attempt.date}</div>
            <div class="attempt-score">${attempt.score.toFixed(1)} <span style="font-size:0.7rem; color:var(--text-muted)">/ 10</span></div>
            <div class="attempt-status ${statusClass}">${attempt.status}</div>
        `;
        container.appendChild(card);
    });
}

function getOrdinal(n) {
    const s = ["th", "st", "nd", "rd"],
        v = n % 100;
    return (s[(v - 20) % 10] || s[v] || s[0]);
}

// --- Resume Analysis ---
async function analyzeResume() {
    const fileInput = document.getElementById('resume-file');
    const textInput = document.getElementById('resume-text');
    const resumeText = textInput.value.trim();

    if (!fileInput.files[0] && !resumeText) {
        alert("Please upload a PDF or enter resume text.");
        return;
    }

    const btn = document.querySelector('#view-input .btn');
    btn.textContent = "Analyzing...";
    btn.disabled = true;

    const formData = new FormData();
    if (fileInput.files[0]) {
        formData.append('resume_file', fileInput.files[0]);
    }
    if (resumeText) {
        formData.append('resume_text', resumeText);
    }

    try {
        const response = await fetch('/analyze_resume', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errText = await response.text();
            throw new Error(`Server Error: ${response.status} - ${errText}`);
        }
        const data = await response.json();
        console.log("Analysis Data:", data);

        document.getElementById('out-name').textContent = data.name || "Candidate";
        document.getElementById('out-email').textContent = data.email || "Not Found";

        // Update Summary Card
        document.getElementById('sum-total').textContent = data.summary?.total || 0;
        document.getElementById('sum-adv').textContent = data.summary?.advanced || 0;
        document.getElementById('sum-int').textContent = data.summary?.intermediate || 0;
        document.getElementById('sum-beg').textContent = data.summary?.beginner || 0;

        // Update Category Grid
        const categoryContainer = document.getElementById('category-container');
        categoryContainer.innerHTML = '';

        if (data.categorized_skills && Object.keys(data.categorized_skills).length > 0) {
            for (const [catName, skills] of Object.entries(data.categorized_skills)) {
                if (skills.length === 0) continue;

                const card = document.createElement('div');
                card.className = 'category-card';
                card.innerHTML = `
                    <div class="category-title">${catName}</div>
                    <div class="category-skills-list">
                        ${skills.map(s => `<span class="skill-tag-v2">${s}</span>`).join('')}
                    </div>
                `;
                categoryContainer.appendChild(card);
            }
            currentSkills = data.skills;
        } else {
            categoryContainer.innerHTML = '<div style="grid-column: 1/-1; text-align: center; color: var(--text-muted); padding: 2rem;">No technical skills categorized.</div>';
        }

        switchView('view-analysis');

    } catch (e) {
        console.error(e);
        alert("An error occurred during analysis.");
        btn.textContent = "Analyze Profile";
        btn.disabled = false;
    }
}

// --- Technical Round ---
async function startTechnicalRound() {
    const btn = document.querySelector('#view-analysis .btn');
    btn.textContent = "Loading Interview...";
    btn.disabled = true;

    const response = await fetch('/generate_questions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ skills: currentSkills })
    });
    const data = await response.json();

    // Store tech questions
    techQuestionsData = data.questions;

    const container = document.getElementById('tech-questions-container');
    container.innerHTML = '';

    data.questions.forEach((qObj, index) => {
        const div = document.createElement('div');
        div.className = 'question-card';

        // Generate radio button options
        const optionsHTML = qObj.options.map((option, optIndex) => `
            <label class="mcq-option">
                <input type="radio" name="question-${index}" value="${optIndex}" class="mcq-radio">
                <span class="option-text">${option}</span>
            </label>
        `).join('');

        div.innerHTML = `
            <div class="question-header">
                <span class="question-tag">${qObj.topic}</span>
                <span style="color: var(--text-muted); font-size: 0.8rem;">Question ${index + 1} of ${data.questions.length}</span>
            </div>
            <div class="question-text">${qObj.text}</div>
            <div class="mcq-options-container" data-question-index="${index}">
                ${optionsHTML}
            </div>
        `;
        container.appendChild(div);
    });

    switchView('view-tech');
}

async function submitTechAnswers() {
    const containers = document.querySelectorAll('.mcq-options-container');
    let answered = 0;

    containers.forEach(container => {
        const questionIndex = container.getAttribute('data-question-index');
        const selected = container.querySelector(`input[name="question-${questionIndex}"]:checked`);
        if (selected) answered++;
    });

    if (answered === 0) {
        alert("Please answer at least one technical question to proceed.");
        return;
    }
    startCodeRound();
}


// --- Code Assessment Round ---
async function startCodeRound() {
    const btn = document.querySelector('#view-tech .btn');
    if (btn) {
        btn.textContent = "Loading Challenge...";
        btn.disabled = true;
    }

    try {
        const response = await fetch('/generate_code_challenge', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ skills: currentSkills })
        });
        const data = await response.json();
        codeChallenges = data.challenges;
        currentCodeIndex = 0;
        accumulatedCodeScore = 0;

        loadCurrentChallenge();
        switchView('view-code');
    } catch (e) {
        console.error("Code challenge error", e);
        // Error Locking: Do NOT proceed to HR
        const btn = document.querySelector('#view-tech .btn');
        if (btn) {
            btn.textContent = "System Error - Retry";
            btn.disabled = false;
        }
        alert("CRITICAL: Code Assessment System Unavailable.\nWorkflow Locked.\nPlease retry.");
        return;
    }
}

function loadCurrentChallenge() {
    const challenge = codeChallenges[currentCodeIndex];
    const displayLang = challenge.lang.charAt(0).toUpperCase() + challenge.lang.slice(1);
    document.getElementById('code-title').textContent = `${challenge.title} (${displayLang})`;
    document.getElementById('code-desc').textContent = challenge.desc;
    document.getElementById('code-editor').value = challenge.template;

    const progress = document.getElementById('challenge-progress');
    if (progress) progress.textContent = `Task ${currentCodeIndex + 1} of 5`;

    // Refresh CodeMirror if it's already initialized
    if (typeof editor !== 'undefined') {
        editor.setValue(challenge.template);
        setTimeout(() => editor.refresh(), 50);
    }
}

let codeScoreRaw = 0; // Keeping for compatibility with evaluate payload

async function submitCodeAssessment() {
    const code = document.getElementById('code-editor').value;
    const btn = document.querySelector('#view-code .btn');
    btn.textContent = "Evaluating...";
    btn.disabled = true;

    try {
        const challenge = codeChallenges[currentCodeIndex];
        const response = await fetch('/submit_code', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                code: code,
                title: challenge.title,
                desc: challenge.desc,
                lang: challenge.lang
            })
        });
        const data = await response.json();
        accumulatedCodeScore += data.score;

        if (currentCodeIndex < 4) {
            currentCodeIndex++;
            btn.textContent = "Moving to Next Task...";
            setTimeout(() => {
                loadCurrentChallenge();
                btn.textContent = "Run & Submit";
                btn.disabled = false;
            }, 1000);
        } else {
            codeScoreRaw = accumulatedCodeScore / 5;
            // Move to HR Round
            startHRRound();
        }
    } catch (e) {
        console.error(e);
        // Error Locking: Do NOT proceed to HR
        const btn = document.querySelector('#view-code .btn');
        btn.textContent = "Submission Failed - Retry";
        btn.disabled = false;
        alert("CRITICAL: Submission Failed.\nWorkflow Locked.\nPlease retry.");
        return;
    }
}



// --- AI Video HR Round ---
async function startHRRound() {
    const response = await fetch('/get_hr_questions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ skills: currentSkills })
    });
    const data = await response.json();
    hrQuestions = data.questions;
    currentHRIndex = 0;
    hrAnswers = [];

    // Reset Metrics
    totalFrames = 0;
    faceDetectedFrames = 0;
    happyFrames = 0;
    neutralFrames = 0;
    proctoringWarnings = 0;
    deviationTimer = 0;
    proctoringTerminationActive = false;
    document.getElementById('warning-count').textContent = '0';
    document.getElementById('proctoring-warning-badge').style.display = 'none';
    document.getElementById('proctoring-msg').textContent = '';

    switchView('view-hr');
    startCallTimer();

    try {
        const video = document.getElementById('user-webcam');
        if (!video.srcObject) {
            const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
            video.srcObject = stream;
        }

        document.getElementById('hr-question-text').textContent = "Loading AI Face Models...";

        // Load Face API Models (including Landmarks for head pose)
        await Promise.all([
            faceapi.nets.tinyFaceDetector.loadFromUri('https://justadudewhohacks.github.io/face-api.js/models'),
            faceapi.nets.faceLandmark68Net.loadFromUri('https://justadudewhohacks.github.io/face-api.js/models'),
            faceapi.nets.faceExpressionNet.loadFromUri('https://justadudewhohacks.github.io/face-api.js/models')
        ]);

        document.getElementById('hr-question-text').textContent = "Models Loaded. Calibrating Position...";
        startFaceDetection();

        setTimeout(() => {
            askHRQuestion();
        }, 2000);

    } catch (err) {
        console.error("Camera/AI Error:", err);
        alert("Could not initialize AI camera. Check permissions/internet.");
        // Fallback flow
        askHRQuestion();
    }
}

function startCallTimer() {
    const timerDisplay = document.getElementById('hr-call-timer');
    if (!timerDisplay) return;

    if (callTimerInterval) clearInterval(callTimerInterval);

    callStartTime = Date.now();
    callTimerInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - callStartTime) / 1000);
        const mins = String(Math.floor(elapsed / 60)).padStart(2, '0');
        const secs = String(elapsed % 60).padStart(2, '0');
        timerDisplay.textContent = `${mins}:${secs}`;

        // Simulate Network Jitter (Visual only)
        const bars = document.querySelectorAll('.signal-bars .bar');
        bars.forEach((bar, i) => {
            bar.style.opacity = Math.random() > 0.1 ? '1' : '0.4';
        });
    }, 1000);
}

function startFaceDetection() {
    const video = document.getElementById('user-webcam');
    const canvas = document.getElementById('overlay-canvas');
    const eyeStatus = document.getElementById('eye-status');
    const exprStatus = document.getElementById('expr-status');

    // Adjust canvas to match video (Candidate side)
    const displaySize = { width: video.offsetWidth, height: video.offsetHeight };
    faceapi.matchDimensions(canvas, displaySize);

    faceDetectionInterval = setInterval(async () => {
        if (hrQuestions.length === 0 || currentHRIndex >= hrQuestions.length) return; // Stop if done

        totalFrames++;
        const detections = await faceapi.detectAllFaces(video, new faceapi.TinyFaceDetectorOptions())
            .withFaceLandmarks()
            .withFaceExpressions();

        // Clear canvas
        const context = canvas.getContext('2d');
        context.clearRect(0, 0, canvas.width, canvas.height);

        if (detections && detections.length > 0) {
            // STRICT PROCTORING CHECKS
            if (detections.length > 1) {
                // CASE 1: Multiple Faces Detected
                eyeStatus.textContent = "Multiple Faces!";
                eyeStatus.style.color = "#ff3232";

                // Instant Warning for multi-face
                deviationTimer += 1.0;
                if (deviationTimer >= 2) {
                    issueProctoringWarning("Multiple faces detected! Only the candidate is allowed.");
                    deviationTimer = 0;
                }
            } else {
                // CASE 2: Single Face (Check Orientation)
                const detection = detections[0];
                const landmarks = detection.landmarks;
                const jaw = landmarks.getJawOutline();
                const nose = landmarks.getNose();

                // Head Pose Estimation (Yaw)
                const noseTip = nose[6]; // Tip of nose
                const leftJaw = jaw[0];
                const rightJaw = jaw[16];

                const distLeft = Math.abs(noseTip.x - leftJaw.x);
                const distRight = Math.abs(noseTip.x - rightJaw.x);
                const ratio = distLeft / (distRight + 0.01); // Avoid div by 0

                // Strict "Straight On" Ratio: 0.5 to 2.0 (Ideally ~1.0)
                const isLookingStraight = ratio > 0.4 && ratio < 2.5;

                faceDetectedFrames++;
                const resizedDetections = faceapi.resizeResults(detections, displaySize);
                faceapi.draw.drawDetections(canvas, resizedDetections);
                // faceapi.draw.drawFaceLandmarks(canvas, resizedDetections); // Optional: Debug visual

                // Check Expressions
                const expressions = detection.expressions;
                if (expressions.happy > 0.5) happyFrames++;
                if (expressions.neutral > 0.5) neutralFrames++;

                if (isLookingStraight) {
                    eyeStatus.textContent = "Eye Contact: Good (Straight)";
                    eyeStatus.style.color = "#00ff64";

                    // Valid behavior - Decay warning timer
                    deviationTimer = Math.max(0, deviationTimer - 0.5);
                    if (deviationTimer === 0) {
                        document.getElementById('proctoring-msg').textContent = "";
                    }
                } else {
                    eyeStatus.textContent = "Look Straight at Camera!";
                    eyeStatus.style.color = "#ffcc00";

                    // Looking away is a soft violation
                    deviationTimer += 0.6;
                    if (deviationTimer >= 4) {
                        issueProctoringWarning("Poor eye contact! Please look straight at the camera.");
                        deviationTimer = 0;
                    }
                }

                const dominant = Object.keys(expressions).reduce((a, b) => expressions[a] > expressions[b] ? a : b);
                exprStatus.textContent = `Mood: ${dominant}`;
            }

        } else {
            // CASE 3: No Face (Bad)
            eyeStatus.textContent = "No Face / No Eye Contact";
            eyeStatus.style.color = "#ff3232";

            // Increment deviation timer
            deviationTimer += 0.5;
            if (deviationTimer >= 3) {
                issueProctoringWarning("Face not detected! Please look at the camera.");
                deviationTimer = 0; // Reset after warning
            }
        }

    }, 500); // Check every 500ms
}

function issueProctoringWarning(msg) {
    proctoringWarnings++;
    const badge = document.getElementById('proctoring-warning-badge');
    const msgEl = document.getElementById('proctoring-msg');
    const countEl = document.getElementById('warning-count');

    badge.style.display = 'block';
    countEl.textContent = proctoringWarnings;
    msgEl.textContent = msg;

    // Strict 3-strike rule
    if (proctoringWarnings >= 3) {
        setTimeout(() => {
            terminateInterview("Interview terminated due to repeated eye contact violations (3 warnings).");
        }, 1000); // Small delay to let user see the 3rd warning
    }
}

async function terminateInterview(reason) {
    if (proctoringTerminationActive) return;
    proctoringTerminationActive = true;

    if (callTimerInterval) clearInterval(callTimerInterval);
    if (faceDetectionInterval) clearInterval(faceDetectionInterval);

    // Stop camera
    const video = document.getElementById('user-webcam');
    if (video.srcObject) {
        video.srcObject.getTracks().forEach(track => track.stop());
        video.srcObject = null;
    }

    alert("TERMINATION: " + reason);

    // Collect whatever data we have
    const techData = [];
    document.querySelectorAll('.mcq-options-container').forEach((container, i) => {
        const questionIndex = container.getAttribute('data-question-index');
        const selected = container.querySelector(`input[name="question-${questionIndex}"]:checked`);
        const qObj = techQuestionsData[i];
        if (qObj) {
            techData.push({
                selected_index: selected ? parseInt(selected.value) : -1,
                correct_index: qObj.correct_index,
                topic: qObj.topic,
                explanation: qObj.explanation
            });
        }
    });

    const safeTotal = totalFrames > 0 ? totalFrames : 1;
    const behavioralPayload = {
        eye_contact_score: Math.min(10, Math.round((faceDetectedFrames / safeTotal) * 10)),
        expression_score: Math.min(10, Math.round(((happyFrames + neutralFrames) / safeTotal) * 10)),
        proctoring_warnings: proctoringWarnings
    };

    // Sync to backend
    await fetch('/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            tech_data: techData,
            code_data: { score: codeScoreRaw },
            hr_data: hrAnswers,
            behavioral_data: behavioralPayload,
            email: currentUser ? currentUser.email : null,
            is_terminated: true
        })
    });

    // Finalize UI with fail status
    document.getElementById('final-score').textContent = "0.0";
    document.getElementById('status-badge').textContent = "TERMINATED";
    document.getElementById('status-badge').className = 'status-badge status-fail';

    // Switch to results view directly with reason
    const feedbackEl = document.getElementById('suggestions-list');
    feedbackEl.innerHTML = `<li><strong>Reason:</strong> ${reason}</li><li><strong>Advice:</strong> Please ensure you are in a quiet, well-lit environment with your camera active and eye contact maintained for the entire duration.</li>`;

    switchView('view-result');

    // Refresh history
    if (currentUser) fetchAndShowDashboard();
}

function askHRQuestion() {
    if (currentHRIndex >= hrQuestions.length) {
        finishHRRound();
        return;
    }

    const qObj = hrQuestions[currentHRIndex];
    const text = qObj.q;

    document.getElementById('hr-question-text').textContent = text;
    document.getElementById('hr-answer-transcript').textContent = "Listening for your answer...";
    document.getElementById('hr-answer-input').value = "";

    const utterance = new SpeechSynthesisUtterance(text);

    utterance.onstart = () => {
        updateAIAvatarState('speaking');
        updateAIAvatarState('leaning');
    };
    utterance.onend = () => {
        updateAIAvatarState('idle');
        // Auto-start speech recognition after AI finishes speaking
        if (!isListening) toggleSpeech();
    };

    window.speechSynthesis.speak(utterance);
}

function toggleSpeech() {
    const micBtn = document.getElementById('mic-btn');
    const micIcon = document.getElementById('mic-icon');
    const micText = document.getElementById('mic-text');
    const transcriptEl = document.getElementById('hr-answer-transcript');
    const input = document.getElementById('hr-answer-input');

    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        alert("Speech Recognition is not supported in this browser. Please use Chrome.");
        return;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!recognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = 'en-US';

        recognition.onstart = () => {
            isListening = true;
            micBtn.classList.add('active');
            micIcon.textContent = "🛑";
            if (micText) micText.textContent = "Stop Speaking";
            updateAIAvatarState('listening');
        };

        recognition.onresult = (event) => {
            let totalTranscript = '';
            for (let i = 0; i < event.results.length; ++i) {
                totalTranscript += event.results[i][0].transcript;
            }
            if (totalTranscript) {
                transcriptEl.textContent = totalTranscript;
                input.value = totalTranscript;
                transcriptEl.style.color = "#fff";
            }
        };

        recognition.onerror = (event) => {
            console.error("Speech Error:", event.error);
            stopRecognition();
        };

        recognition.onend = () => {
            isListening = false;
            micBtn.classList.remove('active');
            micIcon.textContent = "🎤";
            if (micText) micText.textContent = "Start Speaking";
            updateAIAvatarState('idle');
            triggerPhysicalGesture('nodding'); // AI nods when user finishes speaking
        };
    }

    if (isListening) {
        stopRecognition();
    } else {
        recognition.start();
    }
}

function stopRecognition() {
    if (recognition) {
        recognition.stop();
        isListening = false;
        document.getElementById('mic-btn').classList.remove('active');
        document.getElementById('mic-icon').textContent = "🎤";
    }
}

function nextHRQuestion() {
    stopRecognition();
    const input = document.getElementById('hr-answer-input');
    const answer = input.value.trim();

    if (!answer) {
        alert("Please provide an answer.");
        return;
    }

    hrAnswers.push({
        answer: answer,
        keywords: hrQuestions[currentHRIndex].k,
        topic: "HR / Behavioral"
    });

    currentHRIndex++;
    askHRQuestion();
}

async function finishHRRound() {
    // Stop Camera & AI
    if (callTimerInterval) clearInterval(callTimerInterval);
    clearInterval(faceDetectionInterval);
    const video = document.getElementById('user-webcam');
    if (video.srcObject) {
        video.srcObject.getTracks().forEach(track => track.stop());
    }

    // 1. Tech Data - Collect MCQ answers
    const containers = document.querySelectorAll('.mcq-options-container');
    const techData = [];

    containers.forEach((container, i) => {
        const questionIndex = container.getAttribute('data-question-index');
        const selected = container.querySelector(`input[name="question-${questionIndex}"]:checked`);
        const qObj = techQuestionsData[i];

        techData.push({
            selected_index: selected ? parseInt(selected.value) : -1,
            correct_index: qObj.correct_index,
            topic: qObj.topic,
            explanation: qObj.explanation
        });
    });



    // 3. Behavioral Data (REAL DATA)
    // Avoid division by zero
    const safeTotal = totalFrames > 0 ? totalFrames : 1;
    const eyeContactRate = (faceDetectedFrames / safeTotal) * 10;
    const expressionRate = ((happyFrames + neutralFrames) / safeTotal) * 10;

    const behavioralPayload = {
        eye_contact_score: Math.min(10, Math.round(eyeContactRate)),
        expression_score: Math.min(10, Math.round(expressionRate)),
        proctoring_warnings: proctoringWarnings
    };

    const btn = document.querySelector('#view-hr .btn');
    btn.textContent = "AI Generating Report...";

    const response = await fetch('/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            tech_data: techData,
            code_data: { score: codeScoreRaw },
            hr_data: hrAnswers,
            behavioral_data: behavioralPayload,
            email: currentUser ? currentUser.email : null
        })
    });

    const data = await response.json();

    // Enforcement Check
    if (response.status === 403) {
        alert("CRITICAL: Evaluation blocked.");
        document.getElementById('final-score').textContent = "0.0";
        document.getElementById('status-badge').textContent = "BLOCKED";
        document.getElementById('status-badge').className = 'status-badge status-fail';
        switchView('view-result');
        return;
    }

    renderResults(data);

    // Refresh history in background
    if (currentUser) {
        fetch('/get_history', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: currentUser.email })
        });
    }
}

// --- Results ---
function renderResults(data) {
    const score = data.final_score;
    const percentage = (score / 10) * 100;

    document.getElementById('final-score').textContent = score;
    document.getElementById('score-circle').style.setProperty('--progress', `${percentage}%`);
    document.getElementById('score-circle').style.borderColor = score >= 6.0 ? '#00ff64' : (score >= 4 ? '#ffcc00' : '#ff3232');

    const statusBadge = document.getElementById('status-badge');
    statusBadge.textContent = data.status;
    statusBadge.className = 'status-badge ' + (data.status === 'Hired' ? '' : 'status-fail');

    // Metrics
    document.getElementById('score-tech').textContent = `${data.tech_avg}`;
    document.getElementById('score-code').textContent = `${data.code_score}`;
    document.getElementById('score-behavior').textContent = `${data.behavioral_score}`;

    document.getElementById('met-comm').textContent = `${data.metrics.comm_skills}/10`;
    document.getElementById('met-eye').textContent = `${data.metrics.eye_contact}/10`;
    document.getElementById('met-expr').textContent = `${data.metrics.expression}/10`;

    // Suggestions Logic
    const suggestionsContainer = document.getElementById('suggestions-container');
    const suggestionsList = document.getElementById('suggestions-list');
    suggestionsList.innerHTML = '';

    if (data.suggestions && data.suggestions.length > 0) {
        suggestionsContainer.classList.remove('hidden');
        data.suggestions.forEach(sugg => {
            const formatted = sugg.replace(/\*\*(.*?)\*\*/g, '<strong style="color: #fff;">$1</strong>');

            const div = document.createElement('div');
            div.className = 'suggestion-item';
            div.innerHTML = `
                <div class="suggestion-icon">➤</div>
                <div>${formatted}</div>
            `;
            suggestionsList.appendChild(div);
        });
    } else {
        suggestionsContainer.classList.add('hidden');
    }

    switchView('view-result');
}

function switchView(viewId) {
    document.querySelectorAll('.container > div').forEach(div => {
        div.classList.add('hidden');
    });
    document.getElementById(viewId).classList.remove('hidden');

    const el = document.getElementById(viewId);
    el.style.animation = 'none';
    el.offsetHeight;
    el.style.animation = 'fadeIn 0.6s ease-out';

    // Trigger micro-animations
    addCardEntranceEffect();

    // Refresh CodeMirror if blocked by previous display:none
    if (viewId === 'view-code' && typeof editor !== 'undefined') {
        setTimeout(() => editor.refresh(), 50);
    }
}
