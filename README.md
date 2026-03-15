# Nexa Assistant

AI-powered personal assistant that integrates web search, Google Calendar, and Gmail through natural language conversation. Features a chain-of-thought verification system where two LLMs collaborate to ensure factual accuracy.

Built with LangGraph, LangChain, and Groq.

## Features

- **Web Search with Chain-of-Thought Verification** — A generator LLM summarizes search results, then a reviewer LLM fact-checks the output. If inaccurate, the reviewer sends corrections and the generator retries. Up to 3 rounds ensure responses are factual with exact numbers from sources.
- **Google Calendar** — View upcoming events and create new ones through natural language (e.g., *"Schedule a meeting with Raj tomorrow at 3pm"*).
- **Gmail** — Read your inbox and send emails conversationally (e.g., *"Send an email to alice@example.com about the project update"*).
- **ReAct Agent** — Uses LangGraph's ReAct architecture for multi-step reasoning. The agent decides which tools to call, processes results, and can chain multiple actions.
- **Conversation Memory** — Maintains context across messages within a session.
- **Visible Reasoning** — Collapsible "Reasoning" panel shows the LLM-to-LLM conversation (generator → reviewer → approval/revision) in real time.
- **Tool Transparency** — Click the `ℹ` icon on any response to see exactly which tools were called and with what arguments.
- **Help Guide** — Built-in instructions overlay with example queries for each tool.

## Architecture

```mermaid
graph LR
    User -->|message| WebUI
    WebUI -->|POST /chat| FastAPI
    FastAPI -->|invoke| ReActAgent
    ReActAgent -->|tool call| SearchNet["Search (Tavily)"]
    ReActAgent -->|tool call| Calendar["Google Calendar"]
    ReActAgent -->|tool call| Gmail["Gmail"]
    SearchNet -->|verified summary| ReActAgent
    Calendar -->|event data| ReActAgent
    Gmail -->|email data| ReActAgent
    ReActAgent -->|response| FastAPI
    FastAPI -->|reply + thinking steps| WebUI
```

### Search Verification Flow

```mermaid
graph TD
    A[User Query] --> B[Tavily Web Search]
    B --> C[Generator LLM: Summarize results]
    C --> D[Reviewer LLM: Fact-check numbers]
    D -->|APPROVED| E[Return verified summary]
    D -->|REVISE: correction| F[Generator retries with feedback]
    F --> D
```

## Project Structure

```
nexa-assistant/
├── server.py               # Entry point — run this to start
├── nexa/
│   ├── config.py           # Environment config (.env loader)
│   ├── llm.py              # LLM instances (generation + review)
│   ├── agent.py            # LangGraph ReAct agent with thinking extraction
│   ├── api.py              # FastAPI routes
│   ├── auth/
│   │   └── google_oauth.py # Shared Google OAuth helper
│   └── tools/
│       ├── search.py       # Web search with chain-of-thought review
│       ├── calendar.py     # Google Calendar tools
│       └── gmail.py        # Gmail tools
├── frontend/
│   ├── index.html          # Chat UI with help overlay
│   ├── style.css           # Dark theme styling
│   └── script.js           # Reasoning display, tool popups, chat logic
├── tests/
│   ├── test_config.py
│   └── test_tools.py
├── requirements.txt
├── .env.example
└── .gitignore
```

## Setup

### Prerequisites

- Python 3.11+
- A [Groq API key](https://console.groq.com/) (free tier available)
- A [Tavily API key](https://tavily.com/) (free tier available)
- Google Cloud project with Calendar and Gmail APIs enabled

### Installation

```bash
git clone https://github.com/yourusername/nexa-assistant.git
cd nexa-assistant

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your actual API keys
```

### Google OAuth Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project and enable **Google Calendar API** and **Gmail API**
3. Go to **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID** → **Desktop App**
4. Download the JSON and save as `credentials.json` in the project root
5. On first run, a browser window opens for authorization — tokens are cached automatically

### Run

```bash
python server.py
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

## Tech Stack

| Component | Technology |
|-----------|-----------|
| LLM | Groq (Llama 4 Scout 17B) |
| Agent Framework | LangGraph + LangChain |
| Web Search | Tavily Search API |
| Backend | FastAPI + Uvicorn |
| Frontend | HTML, CSS, JavaScript |
| Google APIs | Calendar API v3, Gmail API v1 |
| Auth | Google OAuth 2.0 |

## How It Works

1. **User sends a message** via the web chat UI
2. **FastAPI** receives the request and passes it to the LangGraph ReAct agent
3. **Agent** reasons about the query and decides which tool(s) to call
4. **Tools** execute (search the web, read calendar, send email) and return structured data
5. **For search queries**, the chain-of-thought verification kicks in:
   - Generator LLM summarizes the search results
   - Reviewer LLM checks every number against the raw sources
   - If any number is wrong, the reviewer sends a correction and the generator retries
6. **Response** is sent back with the reply, reasoning steps, and tool usage metadata
7. **Frontend** renders the answer with a collapsible reasoning panel and tool info icon
