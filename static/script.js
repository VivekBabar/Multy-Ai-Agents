// Session State Configuration
let threadId = localStorage.getItem("nexus_session_id") || generateSessionId();
localStorage.setItem("nexus_session_id", threadId);
let isSpeakingEnabled = true;
let isListening = false;
let recognition = null;
let jarvisVoiceActive = false;
let isMuted = false;
let visualizer = null;

// DOM References
const chatMessages = document.getElementById("chatMessages");
const userInput = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const sessionIdVal = document.getElementById("sessionIdVal");
const newSessionBtn = document.getElementById("newSessionBtn");
const activeProvider = document.getElementById("activeProvider");
const statusDot = document.getElementById("statusDot");

// Media Drawer references
const mediaContainer = document.getElementById("mediaContainer");
const mediaHeaderTitle = document.getElementById("mediaHeaderTitle");
const mediaBody = document.getElementById("mediaBody");
const closeMediaBtn = document.getElementById("closeMediaBtn");

// Settings Modal references
const keysModal = document.getElementById("keysModal");
const openKeysBtn = document.getElementById("openKeysBtn");
const closeKeysBtn = document.getElementById("closeKeysBtn");
const saveKeysBtn = document.getElementById("saveKeysBtn");
const geminiKeyInput = document.getElementById("geminiKeyInput");
const openaiKeyInput = document.getElementById("openaiKeyInput");

// Initialize application on load
window.addEventListener("DOMContentLoaded", () => {
    sessionIdVal.textContent = threadId;
    updateStatus();
    
    // Attach Event Listeners
    sendBtn.addEventListener("click", handleSend);
    userInput.addEventListener("keypress", (e) => {
        if (e.key === "Enter") handleSend();
    });
    newSessionBtn.addEventListener("click", resetSession);
    
    openKeysBtn.addEventListener("click", () => keysModal.classList.add("open"));
    closeKeysBtn.addEventListener("click", () => keysModal.classList.remove("open"));
    saveKeysBtn.addEventListener("click", saveCredentials);
    closeMediaBtn.addEventListener("click", collapseMediaDrawer);
    
    // Voice elements listeners
    const speakToggleBtn = document.getElementById("speakToggleBtn");
    const micBtn = document.getElementById("micBtn");
    
    speakToggleBtn.addEventListener("click", toggleVoiceSynthesis);
    micBtn.addEventListener("click", toggleSpeechRecognition);
    
    // Jarvis Floating Button and Overlay Event Listeners
    const jarvisFloatingBtn = document.getElementById("jarvisFloatingBtn");
    const closeJarvisOverlayBtn = document.getElementById("closeJarvisOverlayBtn");
    const voiceMuteBtn = document.getElementById("voiceMuteBtn");
    const voiceCloseBtn = document.getElementById("voiceCloseBtn");

    if (jarvisFloatingBtn) {
        jarvisFloatingBtn.addEventListener("click", activateJarvisVoiceMode);
    }
    if (closeJarvisOverlayBtn) {
        closeJarvisOverlayBtn.addEventListener("click", deactivateJarvisVoiceMode);
    }
    if (voiceMuteBtn) {
        voiceMuteBtn.addEventListener("click", toggleJarvisMute);
    }
    if (voiceCloseBtn) {
        voiceCloseBtn.addEventListener("click", deactivateJarvisVoiceMode);
    }
    
    initSpeechRecognition();
    loadChatHistory();
    
    // Close modal on outside click
    window.addEventListener("click", (e) => {
        if (e.target === keysModal) keysModal.classList.remove("open");
    });
});

/**
 * Generate a random short alphanumeric string for session separation.
 */
function generateSessionId() {
    return 'session_' + Math.random().toString(36).substring(2, 7) + Math.random().toString(36).substring(2, 5);
}

/**
 * Reset conversational session and checkpointer history.
 */
function resetSession() {
    threadId = generateSessionId();
    localStorage.setItem("nexus_session_id", threadId);
    sessionIdVal.textContent = threadId;
    chatMessages.innerHTML = `
        <div class="message system">
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="msg-content">
                <p>🔄 Conversation session has been reset. Memory cleared.</p>
            </div>
        </div>
    `;
    collapseMediaDrawer();
    resetGraphVisuals();
}

/**
 * Loads previous chat history for the active session from server storage.
 */
async function loadChatHistory() {
    try {
        const response = await fetch(`/api/history/${threadId}`);
        if (response.ok) {
            const data = await response.json();
            const history = data.history || [];
            if (history.length > 0) {
                // Clear welcome greetings
                chatMessages.innerHTML = "";
                
                // Render elements sequentially
                history.forEach(msg => {
                    const sender = msg.role === "user" ? "user" : "system";
                    appendMessage(msg.content, sender);
                });
            }
        }
    } catch (e) {
        console.error("Vocal memory extraction error:", e);
    }
}

/**
 * Query LLM status API and update UI indicator panel.
 */
async function updateStatus() {
    try {
        const response = await fetch("/api/status");
        const data = await response.json();
        
        activeProvider.textContent = data.active_provider;
        statusDot.className = "status-dot"; // reset
        
        if (data.active_provider === "Smart Mock LLM") {
            statusDot.classList.add("yellow");
        } else {
            statusDot.classList.add("green");
        }
    } catch (e) {
        console.error("Error checking system status", e);
        activeProvider.textContent = "Offline";
        statusDot.className = "status-dot";
    }
}

/**
 * Submit API keys configurations to backend in-memory storage.
 */
async function saveCredentials() {
    const gemini = geminiKeyInput.value.trim();
    const openai = openaiKeyInput.value.trim();
    
    saveKeysBtn.disabled = true;
    saveKeysBtn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i> Saving...`;
    
    try {
        const response = await fetch("/api/keys", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                gemini_key: gemini || null,
                openai_key: openai || null
            })
        });
        
        if (response.ok) {
            await updateStatus();
            keysModal.classList.remove("open");
            // Clear inputs for security
            geminiKeyInput.value = "";
            openaiKeyInput.value = "";
        } else {
            alert("Failed to update credentials on server.");
        }
    } catch (e) {
        console.error("Save credentials failed", e);
        alert("Server error occurred while saving keys.");
    } finally {
        saveKeysBtn.disabled = false;
        saveKeysBtn.innerHTML = `<i class="fa-solid fa-check"></i> Save Credentials`;
    }
}

/**
 * Handle sending user input message to Backend.
 */
async function handleSend() {
    const message = userInput.value.trim();
    if (!message) return;
    
    userInput.value = "";
    appendMessage(message, "user");
    
    // Add typing indicator
    const typingElem = appendTypingIndicator();
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    // Reset path trace styling
    resetGraphVisuals();
    
    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message: message,
                session_id: threadId
            })
        });
        
        typingElem.remove();
        
        if (response.ok) {
            const data = await response.json();
            
            // 1. Play node trace animations
            await runTraceAnimation(data.trace);
            
            // 2. Append text response
            appendMessage(data.text, "system", data);
            
            // 3. Handle media payloads
            handleMediaPayload(data);
            
            // 4. Speak response out loud (Jarvis Mode)
            if (!data.play_music_id && !data.play_video_id) {
                speakText(data.text);
            } else {
                window.speechSynthesis.cancel();
            }
            
        } else {
            const err = await response.json();
            appendMessage(`❌ Error: ${err.detail || "Server communication failed."}`, "system");
        }
    } catch (e) {
        typingElem.remove();
        console.error(e);
        appendMessage(`❌ Connection lost. Verify server is running on port 8000.`, "system");
    } finally {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}

/**
 * Appends a bubble to the chat logs.
 */
function appendMessage(text, sender, meta = null) {
    const messageDiv = document.createElement("div");
    messageDiv.classList.add("message", sender);
    
    const avatar = document.createElement("div");
    avatar.classList.add("avatar");
    avatar.innerHTML = sender === "user" 
        ? `<i class="fa-solid fa-user"></i>` 
        : `<i class="fa-solid fa-robot"></i>`;
        
    const content = document.createElement("div");
    content.classList.add("msg-content");
    
    // Convert basic markdown tags (*bold*, \n, lists) to safe HTML
    let formattedText = formatMarkdown(text);
    content.innerHTML = formattedText;
    
    // Check if there are search cards or video collections to append underneath the text
    if (meta) {
        if (meta.web_results && meta.web_results.length > 0) {
            const webGrid = renderWebResults(meta.web_results);
            content.appendChild(webGrid);
        }
        
        if (meta.youtube_results && meta.youtube_results.length > 0) {
            const ytGrid = renderYoutubeResults(meta.youtube_results);
            content.appendChild(ytGrid);
        }
        
        if (meta.music_results && meta.music_results.length > 0) {
            const musicGrid = renderMusicResults(meta.music_results);
            content.appendChild(musicGrid);
        }
    }
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    chatMessages.appendChild(messageDiv);
    
    // Auto-scroll chat window
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return messageDiv;
}

/**
 * Creates and appends typing animation bubble.
 */
function appendTypingIndicator() {
    const indicatorDiv = document.createElement("div");
    indicatorDiv.classList.add("message", "system");
    
    const avatar = document.createElement("div");
    avatar.classList.add("avatar");
    avatar.innerHTML = `<i class="fa-solid fa-robot"></i>`;
    
    const content = document.createElement("div");
    content.classList.add("msg-content");
    content.innerHTML = `
        <div class="typing-indicator">
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
        </div>
    `;
    
    indicatorDiv.appendChild(avatar);
    indicatorDiv.appendChild(content);
    chatMessages.appendChild(indicatorDiv);
    return indicatorDiv;
}

/**
 * Format markdown markers into readable HTML elements.
 */
function formatMarkdown(text) {
    if (!text) return "";
    let html = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
        
    // Bold syntax **text**
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    // Italic syntax *text*
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
    // Backticks inline code `code`
    html = html.replace(/`(.*?)`/g, '<code>$1</code>');
    // Markdown link syntax [anchor](url)
    html = html.replace(/\[(.*?)\]\((.*?)\)/g, '<a href="$2" target="_blank" class="chat-link">$1 <i class="fa-solid fa-up-right-from-square" style="font-size:10px;"></i></a>');
    
    // Convert newlines
    html = html.replace(/\n/g, "<br>");
    return html;
}

/**
 * Renders structured Web search result card grid.
 */
function renderWebResults(results) {
    const grid = document.createElement("div");
    grid.classList.add("search-results-grid");
    
    results.forEach(res => {
        const card = document.createElement("div");
        card.classList.add("search-card");
        
        card.innerHTML = `
            <h4><a href="${res.link}" target="_blank">${res.title}</a></h4>
            <p>${res.snippet || ""}</p>
            <span>${res.link}</span>
        `;
        grid.appendChild(card);
    });
    return grid;
}

/**
 * Renders YouTube search results cards.
 */
function renderYoutubeResults(results) {
    const grid = document.createElement("div");
    grid.classList.add("videos-results-grid");
    
    results.forEach(res => {
        const card = document.createElement("div");
        card.classList.add("video-search-card");
        card.addEventListener("click", () => playInlineVideo(res.id, res.title));
        
        card.innerHTML = `
            <div class="video-thumb" style="background-image: url('${res.thumbnail}')">
                <div class="video-play-overlay">
                    <i class="fa-solid fa-play"></i>
                </div>
            </div>
            <div class="video-search-title">${res.title}</div>
        `;
        grid.appendChild(card);
    });
    return grid;
}

/**
 * Renders Music search suggestion cards.
 */
function renderMusicResults(results) {
    const grid = document.createElement("div");
    grid.classList.add("videos-results-grid");
    
    results.forEach(res => {
        const card = document.createElement("div");
        card.classList.add("video-search-card");
        card.style.borderColor = "var(--border-color)";
        card.addEventListener("click", () => playInlineMusic(res.id, res.title));
        
        card.innerHTML = `
            <div class="video-thumb" style="background-image: url('${res.thumbnail}')">
                <div class="video-play-overlay" style="background: rgba(255, 0, 127, 0.4);">
                    <i class="fa-solid fa-music" style="filter: drop-shadow(0 0 8px var(--neon-pink-glow));"></i>
                </div>
            </div>
            <div class="video-search-title">${res.title}</div>
        `;
        grid.appendChild(card);
    });
    return grid;
}

/**
 * Handle incoming media commands like playing video, playing music, or showing images.
 */
function handleMediaPayload(data) {
    if (data.play_video_id) {
        playInlineVideo(data.play_video_id, data.text.split("▶️ Now playing:")?.[1]?.trim() || "YouTube Video");
    } 
    else if (data.play_music_id) {
        playInlineMusic(data.play_music_id, data.text.split("🎵 Playing:")?.[1]?.trim() || "Music Stream");
    }
    else if (data.image_url) {
        displayAIImage(data.image_url, data.text.split("🎨 Generated Image for:")?.[1]?.trim() || "Creative Prompt");
    }
}

/**
 * Expand drawer and load YouTube video.
 */
function playInlineVideo(id, title) {
    window.speechSynthesis.cancel();
    expandMediaDrawer();
    mediaHeaderTitle.innerHTML = `<i class="fa-brands fa-youtube" style="color: #ff3333"></i> Video Player`;
    mediaBody.innerHTML = `
        <div class="yt-player-wrapper">
            <iframe src="https://www.youtube.com/embed/${id}?autoplay=1" allow="autoplay; encrypted-media" allowfullscreen></iframe>
        </div>
        <div class="video-meta-card">
            <h4>${title}</h4>
            <span>Link: https://www.youtube.com/watch?v=${id}</span>
        </div>
    `;
}

/**
 * Expand drawer, load YouTube audio and play wave animations.
 */
function playInlineMusic(id, title) {
    window.speechSynthesis.cancel();
    expandMediaDrawer();
    mediaHeaderTitle.innerHTML = `<i class="fa-solid fa-music" style="color: var(--neon-pink)"></i> Music Console`;
    mediaBody.innerHTML = `
        <div class="yt-player-wrapper" style="height: 0; padding: 0; border: none; overflow:hidden;">
            <!-- Hidden YouTube player playing audio -->
            <iframe src="https://www.youtube.com/embed/${id}?autoplay=1" allow="autoplay; encrypted-media"></iframe>
        </div>
        
        <div class="music-playing-card">
            <div class="music-disc">
                <div class="music-center-dot"></div>
            </div>
            <div class="music-waves">
                <span class="music-bar"></span>
                <span class="music-bar"></span>
                <span class="music-bar"></span>
                <span class="music-bar"></span>
                <span class="music-bar"></span>
                <span class="music-bar"></span>
            </div>
        </div>

        <div class="video-meta-card" style="border-color: var(--neon-pink-glow)">
            <h4>${title}</h4>
            <span style="color: var(--neon-pink)">🎵 Audio streaming active</span>
        </div>
    `;
}

/**
 * Expand drawer and display AI generated image.
 */
function displayAIImage(url, prompt) {
    expandMediaDrawer();
    mediaHeaderTitle.innerHTML = `<i class="fa-solid fa-image" style="color: #ffb703"></i> Creative Studio`;
    mediaBody.innerHTML = `
        <div class="generated-image-card">
            <img src="${url}" alt="AI Generated Image" id="aiGenImg" />
        </div>
        <div class="image-meta-card">
            <div class="image-prompt-text">Prompt: "${prompt}"</div>
            <button class="download-img-btn" onclick="window.open('${url}', '_blank')">
                <i class="fa-solid fa-arrow-down-from-bracket"></i> Download Full Image
            </button>
        </div>
    `;
}

function expandMediaDrawer() {
    mediaContainer.classList.remove("collapsed");
}

function collapseMediaDrawer() {
    mediaContainer.classList.add("collapsed");
    mediaBody.innerHTML = `
        <div class="media-placeholder">
            <i class="fa-solid fa-photo-film"></i>
            <p>No media playing.</p>
            <span>Trigger YouTube, Music, or Image agents to see interactive content.</span>
        </div>
    `;
}

// ==========================================================================
// 🔹 ANIMATED FLOW GRAPH CONTROLLER
// ==========================================================================

/**
 * Resets all glowing and active classes on execution flow elements.
 */
function resetGraphVisuals() {
    document.querySelectorAll(".graph-node, .agent-subnode").forEach(node => {
        node.classList.remove("active-node");
    });
    document.querySelectorAll(".graph-connector").forEach(conn => {
        conn.classList.remove("active");
    });
}

/**
 * Animate the flow sequence along the route step-by-step.
 */
async function runTraceAnimation(trace) {
    if (!trace || trace.length === 0) return;
    
    // Helper to pause execution flow visually
    const sleep = (ms) => new Promise(res => setTimeout(res, ms));
    
    resetGraphVisuals();
    
    // Step 1: User Input Lights Up
    const nodeUser = document.getElementById("node-user");
    if (nodeUser) nodeUser.classList.add("active-node");
    await sleep(250);
    
    // Step 2: Animate line to Router
    const connUserRouter = document.getElementById("conn-user-router");
    if (connUserRouter) connUserRouter.classList.add("active");
    await sleep(400);
    
    // Step 3: Router Node Lights Up
    const nodeRouter = document.getElementById("node-router");
    if (nodeRouter) nodeRouter.classList.add("active-node");
    await sleep(300);
    
    // Find matching agent triggered (should be in the trace)
    const triggeredAgent = trace.find(t => t !== "router" && t !== "output");
    
    if (triggeredAgent) {
        // Step 4: Animate line from Router to Agent Group
        const connRouterAgent = document.getElementById("conn-router-agent");
        if (connRouterAgent) connRouterAgent.classList.add("active");
        await sleep(400);
        
        // Step 5: Highlight specific agent sub-node
        const agentSubnode = document.getElementById(`node-${triggeredAgent}`);
        if (agentSubnode) {
            agentSubnode.classList.add("active-node");
            await sleep(450);
        }
        
        // Step 6: Animate line from Agent to Output
        const connAgentOutput = document.getElementById("conn-agent-output");
        if (connAgentOutput) connAgentOutput.classList.add("active");
        await sleep(400);
    }
    
    // Step 7: Output Lights Up
    const nodeOutput = document.getElementById("node-output");
    if (nodeOutput) nodeOutput.classList.add("active-node");
    await sleep(200);
}

// ==========================================================================
// 🔹 SPEECH SYNTHESIS VOICE HELPERS (FEMALE ASSISTANT PROFILE)
// ==========================================================================

/**
 * Searches the browser SpeechSynthesis registry and picks a premium female English voice.
 */
function getFemaleVoice() {
    const voices = window.speechSynthesis.getVoices();
    
    // 1. Look for known high quality female voices
    let selectedVoice = voices.find(v => {
        const name = v.name.toLowerCase();
        return name.includes("zira") || 
               name.includes("samantha") || 
               name.includes("hazel") || 
               name.includes("female") || 
               name.includes("siri") ||
               name.includes("victoria") ||
               name.includes("elizabeth") ||
               name.includes("google us english") ||
               name.includes("google uk english female");
    });
    
    // 2. Fall back to any English voice
    if (!selectedVoice) {
        selectedVoice = voices.find(v => v.lang.includes("en"));
    }
    
    return selectedVoice;
}

if (window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = () => {
        getFemaleVoice();
    };
}

// ==========================================================================
// 🔹 STANDARD TYPING MODE VOICE PROTOCOLS
// ==========================================================================

/**
 * Toggle Jarvis Voice synthesis response.
 */
function toggleVoiceSynthesis() {
    isSpeakingEnabled = !isSpeakingEnabled;
    const btn = document.getElementById("speakToggleBtn");
    if (isSpeakingEnabled) {
        btn.classList.add("active");
        btn.innerHTML = `<i class="fa-solid fa-volume-high"></i> Voice On`;
        speakText("Jarvis voice protocol activated.");
    } else {
        btn.classList.remove("active");
        btn.innerHTML = `<i class="fa-solid fa-volume-xmark"></i> Voice Off`;
        window.speechSynthesis.cancel();
    }
}

/**
 * Clean system outputs and use Browser SpeechSynthesis to speak the response.
 */
function speakText(text) {
    if (!isSpeakingEnabled || !text || jarvisVoiceActive) return;
    
    let cleanText = text;
    
    // Truncate text before auxiliary lists, headers, or URL payloads
    const splitters = [
        "🌐 Sources Found", "🌐 Web Results", "📺 YouTube Search Results", "📺 Results",
        "📻 Alternative Tracks", "📻 Other suggestions", "WEB_RESULTS_JSON",
        "YOUTUBE_RESULTS_JSON", "MUSIC_RESULTS_JSON", "PLAY_VIDEO_ID",
        "PLAY_MUSIC_ID", "IMAGE_URL"
    ];
    
    for (const splitter of splitters) {
        cleanText = cleanText.split(splitter)[0];
    }
    
    // Clean emojis and styling elements
    cleanText = cleanText
        .replace(/💡?\s*\*\*?Synthesis\*\*?:\s*/i, "")
        .replace(/💡?\s*\*\*?Deep Synthesis Report\*\*?:\s*/i, "")
        .replace(/🧮?\s*\*\*?(Calculation Result|Calculation)\*\*?:\s*/i, "")
        .replace(/\*\*.*?\*\*/g, "$1") // clear bold markers but keep text
        .replace(/\*/g, "")
        .replace(/`.*?`/g, "")
        .replace(/\[.*?\]\(.*?\)/g, "$1")
        .replace(/<[^>]*>/g, "") // clear html
        .trim();

    if (!cleanText) return;
        
    window.speechSynthesis.cancel();
    
    const utterance = new SpeechSynthesisUtterance(cleanText);
    
    // Assign female voice
    const femaleVoice = getFemaleVoice();
    if (femaleVoice) utterance.voice = femaleVoice;
    
    utterance.rate = 1.05; // Fast clear vocal flow
    utterance.pitch = 1.25; // Vocal range
    
    window.speechSynthesis.speak(utterance);
}

// ==========================================================================
// 🔹 JARVIS VOICE ASSISTANT INTERACTIVE HOLOGRAPHIC OVERLAY
// ==========================================================================

/**
 * Activate Jarvis Voice Interface Overlay Modal and speak initial greeting.
 */
function activateJarvisVoiceMode() {
    jarvisVoiceActive = true;
    isMuted = false;
    
    const overlay = document.getElementById("jarvisVoiceOverlay");
    overlay.classList.add("open");
    
    // Initialize & start canvas particle visualizer
    if (!visualizer) {
        visualizer = new NeuronVisualizer("jarvisCanvas");
    }
    visualizer.setState('idle');
    visualizer.start();
    
    document.getElementById("voiceMuteBtn").classList.remove("active");
    document.getElementById("voiceMuteBtn").innerHTML = `<i class="fa-solid fa-microphone"></i>`;
    document.getElementById("voiceUserText").textContent = "Connecting to Jarvis core...";
    document.getElementById("voiceJarvisText").textContent = "Booting vocal matrix...";
    document.getElementById("jarvisVoiceStatus").textContent = "SYNCING...";
    
    // Cancel any background speech
    window.speechSynthesis.cancel();
    
    // Speech delay to let browser modal transition finish smoothly
    setTimeout(() => {
        if (!jarvisVoiceActive) return;
        speakJarvisVoice("Vocal interface initialized. How can I help you today?");
    }, 850);
}

/**
 * Close Jarvis Voice Interface Overlay Modal, halt all Speech tasks.
 */
function deactivateJarvisVoiceMode() {
    jarvisVoiceActive = false;
    
    const overlay = document.getElementById("jarvisVoiceOverlay");
    if (overlay) overlay.classList.remove("open");
    
    window.speechSynthesis.cancel();
    if (recognition) {
        try {
            recognition.stop();
        } catch(e) {}
    }
    
    if (visualizer) {
        visualizer.stop();
        visualizer.setState('idle');
    }
    
    document.getElementById("voiceUserText").textContent = "Waiting for command...";
    document.getElementById("voiceJarvisText").textContent = "Offline";
}

/**
 * Toggle between active listener mode or mute stance.
 */
function toggleJarvisMute() {
    isMuted = !isMuted;
    const btn = document.getElementById("voiceMuteBtn");
    
    if (isMuted) {
        btn.classList.add("active");
        btn.innerHTML = `<i class="fa-solid fa-microphone-slash"></i>`;
        document.getElementById("jarvisVoiceStatus").textContent = "MUTED";
        if (recognition) {
            try {
                recognition.stop();
            } catch(e) {}
        }
    } else {
        btn.classList.remove("active");
        btn.innerHTML = `<i class="fa-solid fa-microphone"></i>`;
        document.getElementById("jarvisVoiceStatus").textContent = "LISTENING...";
        startJarvisListening();
    }
}

/**
 * Safely fire microphone speech recognition loop.
 */
function startJarvisListening() {
    if (!jarvisVoiceActive || isMuted || !recognition) return;
    
    try {
        recognition.stop();
    } catch(e) {}
    
    setTimeout(() => {
        if (!jarvisVoiceActive || isMuted) return;
        try {
            recognition.start();
        } catch(e) {
            console.warn("Speech recognition failed to spin up:", e);
        }
    }, 150);
}

/**
 * Feed spoken input queries directly to FastAPI endpoint and process responses.
 */
async function handleJarvisVoiceInput(message) {
    if (!message.trim()) {
        if (!isMuted) startJarvisListening();
        return;
    }
    
    // 1. Display user query in dashboard log and background chat window
    document.getElementById("voiceUserText").textContent = message;
    appendMessage(message, "user");
    
    // 2. Set visualizer state to processing
    if (visualizer) visualizer.setState('processing');
    document.getElementById("jarvisVoiceStatus").textContent = "PROCESSING...";
    document.getElementById("voiceJarvisText").textContent = "Accessing central memory graph...";
    
    resetGraphVisuals();
    
    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message: message,
                session_id: threadId
            })
        });
        
        if (response.ok) {
            const data = await response.json();
            
            // Step 2a: Run real-time graph node visual highlight trace
            await runTraceAnimation(data.trace);
            
            // Step 2b: Append textual output to background chat window
            appendMessage(data.text, "system", data);
            
            // Step 2c: Trigger background player displays (videos, music)
            handleMediaPayload(data);
            
            // Step 2d: Speak out response in Jarvis voice overlay
            if (!data.play_music_id && !data.play_video_id) {
                speakJarvisVoice(data.text);
            } else {
                window.speechSynthesis.cancel();
                if (jarvisVoiceActive) {
                    document.getElementById("jarvisVoiceStatus").textContent = "IDLE";
                    if (visualizer) visualizer.setState('idle');
                }
            }
        } else {
            const err = await response.json();
            const errMsg = `System error: ${err.detail || "Server communication failed."}`;
            appendMessage(`❌ ${errMsg}`, "system");
            speakJarvisVoice(errMsg);
        }
    } catch (e) {
        console.error(e);
        const errMsg = "Connection lost. Please check server is running.";
        appendMessage(`❌ ${errMsg}`, "system");
        speakJarvisVoice(errMsg);
    }
}

/**
 * Speaks text using the configured female voice, pulsing the visualizer dynamically.
 */
function speakJarvisVoice(text) {
    if (!jarvisVoiceActive) return;
    
    // Clean string output
    let cleanText = text;
    const splitters = [
        "🌐 Sources Found", "🌐 Web Results", "📺 YouTube Search Results", "📺 Results",
        "📻 Alternative Tracks", "📻 Other suggestions", "WEB_RESULTS_JSON",
        "YOUTUBE_RESULTS_JSON", "MUSIC_RESULTS_JSON", "PLAY_VIDEO_ID",
        "PLAY_MUSIC_ID", "IMAGE_URL"
    ];
    for (const splitter of splitters) {
        cleanText = cleanText.split(splitter)[0];
    }
    
    cleanText = cleanText
        .replace(/💡?\s*\*\*?Synthesis\*\*?:\s*/i, "")
        .replace(/💡?\s*\*\*?Deep Synthesis Report\*\*?:\s*/i, "")
        .replace(/🧮?\s*\*\*?(Calculation Result|Calculation)\*\*?:\s*/i, "")
        .replace(/\*\*.*?\*\*/g, "$1")
        .replace(/\*/g, "")
        .replace(/`.*?`/g, "")
        .replace(/\[.*?\]\(.*?\)/g, "$1")
        .replace(/<[^>]*>/g, "")
        .trim();
        
    if (!cleanText) {
        if (!isMuted) startJarvisListening();
        return;
    }
    
    window.speechSynthesis.cancel();
    
    if (visualizer) visualizer.setState('speaking');
    document.getElementById("jarvisVoiceStatus").textContent = "SPEAKING...";
    document.getElementById("voiceJarvisText").textContent = cleanText;
    
    const utterance = new SpeechSynthesisUtterance(cleanText);
    
    // Assign female voice
    const femaleVoice = getFemaleVoice();
    if (femaleVoice) utterance.voice = femaleVoice;
    
    utterance.rate = 1.02; // Smooth Jarvis flow
    utterance.pitch = 1.25; // Guarantee female pitch
    
    utterance.onend = () => {
        if (jarvisVoiceActive && !isMuted) {
            document.getElementById("jarvisVoiceStatus").textContent = "LISTENING...";
            if (visualizer) visualizer.setState('listening');
            startJarvisListening();
        } else if (jarvisVoiceActive) {
            document.getElementById("jarvisVoiceStatus").textContent = "IDLE";
            if (visualizer) visualizer.setState('idle');
        }
    };
    
    utterance.onerror = (e) => {
        console.error("Vocal synthesis error:", e);
        if (jarvisVoiceActive && !isMuted) {
            document.getElementById("jarvisVoiceStatus").textContent = "LISTENING...";
            if (visualizer) visualizer.setState('listening');
            startJarvisListening();
        }
    };
    
    window.speechSynthesis.speak(utterance);
}

// ==========================================================================
// 🔹 BROWSER WEB SPEECH RECOGNITION INTERFACE
// ==========================================================================

/**
 * Configure Browser Web Speech recognition interface.
 */
function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        console.log("Speech recognition not supported in this browser environment.");
        const mic = document.getElementById("micBtn");
        if (mic) mic.style.display = "none";
        return;
    }
    
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    
    recognition.onstart = () => {
        isListening = true;
        if (jarvisVoiceActive) {
            if (visualizer) visualizer.setState('listening');
            document.getElementById("jarvisVoiceStatus").textContent = "LISTENING...";
            document.getElementById("voiceMuteBtn").classList.add("active");
            document.getElementById("voiceMuteBtn").innerHTML = `<i class="fa-solid fa-microphone"></i>`;
        } else {
            const mic = document.getElementById("micBtn");
            if (mic) mic.classList.add("listening");
            userInput.placeholder = "Listening for your voice command...";
        }
    };
    
    recognition.onerror = (event) => {
        console.error("Speech recognition error:", event.error);
        if (jarvisVoiceActive) {
            // Aborted usually just means it was closed/stopped, not a real fatal error
            if (event.error !== 'no-speech' && event.error !== 'aborted') {
                document.getElementById("jarvisVoiceStatus").textContent = "ERROR: " + event.error;
            }
            // Loop back to listen if no-speech
            if (event.error === 'no-speech' && jarvisVoiceActive && !isMuted) {
                startJarvisListening();
            } else {
                if (visualizer) visualizer.setState('idle');
            }
        } else {
            stopListening();
        }
    };
    
    recognition.onend = () => {
        isListening = false;
        if (jarvisVoiceActive) {
            document.getElementById("voiceMuteBtn").classList.remove("active");
            // If the visualizer is still stuck in listening state, return to idle
            if (visualizer && visualizer.state === 'listening') {
                visualizer.setState('idle');
                document.getElementById("jarvisVoiceStatus").textContent = "IDLE";
            }
        } else {
            stopListening();
        }
    };
    
    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        if (jarvisVoiceActive) {
            handleJarvisVoiceInput(transcript);
        } else {
            userInput.value = transcript;
            handleSend();
        }
    };
}

function toggleSpeechRecognition() {
    if (!recognition) return;
    if (isListening) {
        recognition.stop();
    } else {
        recognition.start();
    }
}

function stopListening() {
    isListening = false;
    const mic = document.getElementById("micBtn");
    if (mic) mic.classList.remove("listening");
    userInput.placeholder = "Ask Nexus anything or click mic to speak...";
}

// ==========================================================================
// 🔹 HTML5 CANVAS 2D PARTICLE MOVEMENT ENGINE (MOVING NEURONS IN CIRCLE)
// ==========================================================================

class NeuronVisualizer {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');
        this.particles = [];
        this.angle = 0;
        this.state = 'idle'; // idle, listening, processing, speaking
        this.animationFrameId = null;
        
        this.resize();
        window.addEventListener('resize', () => this.resize());
        this.initParticles();
    }

    resize() {
        if (!this.canvas) return;
        const rect = this.canvas.parentElement.getBoundingClientRect();
        this.canvas.width = rect.width * window.devicePixelRatio;
        this.canvas.height = rect.height * window.devicePixelRatio;
        this.canvas.style.width = '100%';
        this.canvas.style.height = '100%';
        this.ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
    }

    initParticles() {
        this.particles = [];
        const numParticles = 60;
        
        for (let i = 0; i < numParticles; i++) {
            const t = (i / numParticles) * Math.PI * 2;
            this.particles.push({
                angle: t,
                radiusOffset: (Math.random() - 0.5) * 16,
                speed: 0.002 + Math.random() * 0.003,
                size: 1.2 + Math.random() * 1.8,
                pulseSpeed: 0.03 + Math.random() * 0.04,
                pulsePhase: Math.random() * Math.PI,
                x: 0,
                y: 0
            });
        }
    }

    setState(state) {
        this.state = state;
    }

    start() {
        if (!this.animationFrameId) {
            this.animate();
        }
    }

    stop() {
        if (this.animationFrameId) {
            cancelAnimationFrame(this.animationFrameId);
            this.animationFrameId = null;
        }
    }

    animate() {
        if (!this.canvas) return;
        
        // Logical layout
        const width = this.canvas.width / window.devicePixelRatio;
        const height = this.canvas.height / window.devicePixelRatio;
        const centerX = width / 2;
        const centerY = height / 2;
        
        this.ctx.clearRect(0, 0, width, height);
        
        let baseRadius = 80;
        let speedMultiplier = 1;
        let connectionDist = 45;
        let ringPulse = 0;
        let glowColor = 'rgba(0, 240, 255, '; // Cyan/Blue default

        // Adapt canvas attributes depending on Jarvis voice state
        if (this.state === 'listening') {
            ringPulse = Math.sin(Date.now() * 0.007) * 8;
            speedMultiplier = 1.3;
            connectionDist = 55;
            glowColor = 'rgba(0, 240, 255, '; // Blue pulse
        } else if (this.state === 'processing') {
            ringPulse = Math.sin(Date.now() * 0.02) * 5;
            speedMultiplier = 3.5; // High spin
            connectionDist = 32;
            baseRadius = 70 + Math.sin(Date.now() * 0.015) * 10;
            glowColor = 'rgba(255, 183, 3, '; // Yellow/Orange
        } else if (this.state === 'speaking') {
            ringPulse = Math.sin(Date.now() * 0.012) * 14; // High vibration
            speedMultiplier = 0.75;
            connectionDist = 65;
            glowColor = 'rgba(255, 0, 127, '; // Pink/Red
        } else { // idle
            ringPulse = Math.sin(Date.now() * 0.003) * 3;
            speedMultiplier = 0.4;
            connectionDist = 42;
            glowColor = 'rgba(0, 240, 255, ';
        }

        const currentRadius = baseRadius + ringPulse;

        // Calculate positioning of particles orbiting in circle
        this.particles.forEach(p => {
            p.angle += p.speed * speedMultiplier;
            const r = currentRadius + p.radiusOffset + Math.sin(Date.now() * 0.001 * p.pulseSpeed + p.pulsePhase) * 6;
            p.x = centerX + Math.cos(p.angle) * r;
            p.y = centerY + Math.sin(p.angle) * r;
        });

        // Draw connecting neural pathways (synapses)
        this.ctx.lineWidth = 0.6;
        for (let i = 0; i < this.particles.length; i++) {
            const p1 = this.particles[i];
            for (let j = i + 1; j < this.particles.length; j++) {
                const p2 = this.particles[j];
                const dist = Math.hypot(p1.x - p2.x, p1.y - p2.y);
                if (dist < connectionDist) {
                    const alpha = (1 - dist / connectionDist) * 0.28;
                    this.ctx.strokeStyle = glowColor + alpha + ')';
                    this.ctx.beginPath();
                    this.ctx.moveTo(p1.x, p1.y);
                    this.ctx.lineTo(p2.x, p2.y);
                    this.ctx.stroke();
                }
            }
        }

        // Draw particle nodes
        this.particles.forEach(p => {
            this.ctx.fillStyle = this.state === 'speaking' ? 'rgba(255, 255, 255, 0.95)' : glowColor + '0.9)';
            this.ctx.beginPath();
            this.ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
            this.ctx.fill();

            // Circular glow halos
            if (this.state !== 'idle') {
                this.ctx.fillStyle = glowColor + '0.12)';
                this.ctx.beginPath();
                this.ctx.arc(p.x, p.y, p.size * 3.5, 0, Math.PI * 2);
                this.ctx.fill();
            }
        });

        this.animationFrameId = requestAnimationFrame(() => this.animate());
    }
}
