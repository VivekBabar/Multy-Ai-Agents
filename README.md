# Nexus AI - Voice-Enabled Multi-Agent Assistant Dashboard

Nexus AI is an advanced, local multi-agent workspace built using **LangGraph**, **FastAPI**, and browser-native **Web Speech APIs**. It acts as a local "Jarvis" voice assistant, allowing you to control your laptop, query the web, perform math, create art, and stream media using simple voice commands or typing.

---

## 🌟 Key Features

1. **Jarvis Voice Mode**
   - **Voice Command Dictation**: Click the microphone button to dictate commands using speech-to-text.
   - **Vocal Speech Synthesizer**: Active by default. The assistant speaks answers back in a customized sci-fi vocal style.
   - **Clean Speakable Parser**: The voice output filters out URL headers, markdown formatting, search reference listings, and alternative suggestions, speaking only the direct, relevant answer.

2. **Local OS Control Agent (`agents/system.py`)**
   - **Launch Apps**: Say *"open notepad"*, *"open paint"*, *"open calculator"*, or *"open file explorer"*.
   - **Open Web Tools**: Say *"open youtube"* or *"open browser"* to trigger pages in your default browser.
   - **Open Files/Folders**: Type or say *"open file D:\path\to\document.pdf"* to launch standard Windows document associations.
   - **System Audio Controls**: Say *"mute volume"*, *"unmute volume"*, *"volume up"*, or *"volume down"*.
   - **Power Operations**:
     - Lock your screen: *"lock my laptop"*.
     - Schedule shutdowns/restarts: *"shut down my computer"* (triggers a 60s warning).
     - Abort scheduled shutdown: Say or type *"abort shutdown"* to cancel.

3. **Multi-Provider LLM Integration**
   - **Gemini & OpenAI Support**: Automatically detects API keys in environment variables or inputs via the dashboard settings gear.
   - **Zero-Setup Fallback**: If no API keys are provided, it runs locally out-of-the-box using a custom **Smart Mock LLM** logic, bypassing local Ollama installation dependencies.

4. **Specialized Agents Registry**
   - **Web Agent**: Performs Google/DuckDuckGo searches, fetches snippets, and uses the LLM to write a summarized synthesis.
   - **YouTube Agent**: Performs video queries and displays a responsive thumbnail grid. Clicks embed the video player directly in your media panel.
   - **Music Agent**: Searches YouTube audio tracks, plays the top match automatically, and renders a dynamic wave equalizer.
   - **Calculator Agent**: Safely evaluates math expressions (e.g. `(50 + 20) * 3`) using Python AST.
   - **Image Generator Agent**: Constructs and renders AI art using Pollinations AI.

---

## 📂 Project Structure

```
d:\finalyearproject\agent 2\
├── main.py                     # Configures LangGraph state node registry & transitions
├── router.py                   # Classifier prompt to route queries to correct agents
├── server.py                   # FastAPI server serving API endpoints and static assets
├── static/                     # Glassmorphic UI Dashboard Web assets
│   ├── index.html              # Layout markup (Voice controllers & graph node flows)
│   ├── style.css               # Styling (CSS variables, neon glows, equalizer animations)
│   └── script.js               # Client controller (Speech STT/TTS, path trace animations)
├── utils/
│   └── llm.py                  # Dynamic LLM API connectors & Smart Mock LLM fallback
└── agents/                     # Specialized Agent nodes
    ├── system.py               # Local Windows subprocess wrappers & pycaw volume controllers
    ├── calculator.py           # AST safe mathematical expression parser
    ├── image_generator.py      # AI Image Pollinations generator
    ├── web.py                  # Scrapes search engine snippets and synthesizes summaries
    ├── youtube.py              # Fetches YouTube links and outputs video ID cards
    ├── music.py                # YouTube music search, auto-play, and suggestions
    └── general.py              # Natural conversational context responder
```

---

## 🚀 Setup & Execution

### 1. Installation
Ensure Python 3.10+ is installed. Install workspace dependencies:
```bash
pip install -r requirements.txt
```

### 2. Run the Dashboard
Start the local FastAPI backend server:
```bash
python server.py
```

### 3. Open Web Client
Open your browser and navigate to:
```
http://localhost:8000
```

---

## 🎙️ Sample Commands to Try

- **Greetings**: *"Hello"* or *"Hello Jarvis, this is Vivek"* (triggers personalized welcome).
- **System Control**: *"Open notepad"* / *"mute volume"* / *"lock screen"* / *"shut down computer"*.
- **Math Solver**: *"what is 144 times 12"* or *"calculate log(100)"*.
- **Creative Art**: *"generate image of a cybernetic dragon flying over Tokyo"*.
- **Web Query**: *"who is the current CEO of Microsoft?"* or *"search latest space exploration news"*.
- **Media streams**: *"play coding lofi beats"* / *"search python fastapi tutorials"*.
