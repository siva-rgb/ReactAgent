# ReAct Agent Chat App

A streaming chat interface connecting an HTML/Tailwind UI to a LangGraph ReAct agent via FastAPI.

## Project Structure

```
ReactAgent/
├── main.py
├── simple_react_agent.py   ← your agent file
├── start.py
├── .env
├── requirements.txt
└── static/
    └── index.html          ← Jinja2 serves this at GET /
```

## Setup

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Create .env file
echo "MODEL_API_KEY=your-github-or-openai-key" > .env

# 3. Start the FastAPI server
uvicorn main:app --reload --port 8000
# or: python main.py

# 4. Open index.html in your browser
#    (just double-click it, or serve it)
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /thread/new | Create new conversation thread |
| POST | /chat/stream | Stream agent response (SSE) |

## SSE Event Types

| Type | Fields | Description |
|------|--------|-------------|
| `token` | `content` | One streamed text token |
| `tool_start` | `tool`, `input` | Tool is being called |
| `tool_end` | `result` | Tool returned a result |
| `error` | `message` | Something went wrong |