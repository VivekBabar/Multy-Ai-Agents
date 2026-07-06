// Session State Configuration
let threadId = generateSessionId();
let isSpeakingEnabled = true;
let isListening = false;
let recognition = null;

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
    
    initSpeechRecognition();
    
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
            speakText(data.text);
            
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
    nodeUser.classList.add("active-node");
    await sleep(250);
    
    // Step 2: Animate line to Router
    const connUserRouter = document.getElementById("conn-user-router");
    connUserRouter.classList.add("active");
    await sleep(400);
    
    // Step 3: Router Node Lights Up
    const nodeRouter = document.getElementById("node-router");
    nodeRouter.classList.add("active-node");
    await sleep(300);
    
    // Find matching agent triggered (should be in the trace)
    // E.g. trace might be ["router", "calculator_agent"]
    const triggeredAgent = trace.find(t => t !== "router" && t !== "output");
    
    if (triggeredAgent) {
        // Step 4: Animate line from Router to Agent Group
        const connRouterAgent = document.getElementById("conn-router-agent");
        connRouterAgent.classList.add("active");
        await sleep(400);
        
        // Step 5: Highlight specific agent sub-node
        const agentSubnode = document.getElementById(`node-${triggeredAgent}`);
        if (agentSubnode) {
            agentSubnode.classList.add("active-node");
            await sleep(450);
        }
        
        // Step 6: Animate line from Agent to Output
        const connAgentOutput = document.getElementById("conn-agent-output");
        connAgentOutput.classList.add("active");
        await sleep(400);
    }
    
    // Step 7: Output Lights Up
    const nodeOutput = document.getElementById("node-output");
    nodeOutput.classList.add("active-node");
    await sleep(200);
}

// ==========================================================================
// 🔹 JARVIS VOICE MODE (SPEECH TO TEXT & TEXT TO SPEECH)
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
    if (!isSpeakingEnabled || !text) return;
    
    let cleanText = text;
    
    // Truncate text before auxiliary lists, headers, or URL payloads
    const splitters = [
        "🌐 Sources Found",
        "🌐 Web Results",
        "📺 YouTube Search Results",
        "📺 Results",
        "📻 Alternative Tracks",
        "📻 Other suggestions",
        "WEB_RESULTS_JSON",
        "YOUTUBE_RESULTS_JSON",
        "MUSIC_RESULTS_JSON",
        "PLAY_VIDEO_ID",
        "PLAY_MUSIC_ID",
        "IMAGE_URL"
    ];
    
    for (const splitter of splitters) {
        cleanText = cleanText.split(splitter)[0];
    }
    
    // Clean emojis and styling elements
    cleanText = cleanText
        .replace(/💡?\s*\*\*?Synthesis\*\*?:\s*/i, "")
        .replace(/🧮?\s*\*\*?(Calculation Result|Calculation)\*\*?:\s*/i, "")
        .replace(/\*\*.*?\*\*/g, "$1") // clear bold markers but keep text
        .replace(/\*/g, "")
        .replace(/`.*?`/g, "")
        .replace(/\[.*?\]\(.*?\)/g, "$1")
        .replace(/<[^>]*>/g, ""); // clear html
        
    cleanText = cleanText.trim();
    if (!cleanText) return;
        
    // Stop active speech queue
    window.speechSynthesis.cancel();
    
    const utterance = new SpeechSynthesisUtterance(cleanText);
    
    // Choose nice English speaking assistant voice if possible
    const voices = window.speechSynthesis.getVoices();
    const preferredVoice = voices.find(v => 
        v.lang.includes("en-US") && 
        (v.name.includes("Google") || v.name.includes("Natural") || v.name.includes("David") || v.name.includes("Zira"))
    );
    if (preferredVoice) utterance.voice = preferredVoice;
    
    utterance.rate = 1.05; // Slightly faster Jarvis-like speed
    utterance.pitch = 0.95; // Lower pitch for masculine assistant feel
    
    window.speechSynthesis.speak(utterance);
}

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
        const mic = document.getElementById("micBtn");
        mic.classList.add("listening");
        userInput.placeholder = "Listening for your voice command...";
    };
    
    recognition.onerror = (event) => {
        console.error("Speech recognition error:", event.error);
        stopListening();
    };
    
    recognition.onend = () => {
        stopListening();
    };
    
    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        userInput.value = transcript;
        // Automatically submit the voice transcript
        handleSend();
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
