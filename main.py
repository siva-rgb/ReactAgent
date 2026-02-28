
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
from typing import AsyncGenerator
from simple_react_agent import build_graph
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from langchain_core.messages import AIMessage, HumanMessage
import uuid
from typing import Optional, List
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import json
from fastapi.middleware.cors import CORSMiddleware
import asyncio

app= FastAPI(title="React Agent with Tools")

# Allow the HTML file served from any origin (file://, localhost:*)
app = FastAPI(title="ReAct Agent with Tools")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
templates= Jinja2Templates(directory="static")

class ChatRequest(BaseModel):
    user_response:str
    session_id:str|None=None

class ChatResponse(BaseModel):
    ai_response:str
    session_id: str

# for streaming response
class StreamChatRequest(BaseModel):
    user_response:str
    session_id:str

class StreamThreadResponse(BaseModel):
    session_id:str

graph= build_graph()

def sse(data: dict) -> str:
    """Format a dict as an SSE data line."""
    return f"data: {json.dumps(data)}\n\n"

async def stream_agent(message: str, thread_id: str) -> AsyncGenerator[str, None]:
    """
    Runs the agent and yields SSE events:
      {"type": "token",      "content": "..."}
      {"type": "tool_start", "tool": "...", "input": {...}}
      {"type": "tool_end",   "result": "..."}
      {"type": "error",      "message": "..."}
    """
    config = {"configurable": {"thread_id": thread_id}}

    try:
        async for event in graph.astream_events(
            {"messages": [HumanMessage(content=message)]},
            config=config,
            version="v2",
        ):
            kind = event["event"]

            # ── LLM token ──────────────────────────────────────────────────
            if kind == "on_chat_model_stream":
                chunk = event["data"]["chunk"]
                if chunk.content:
                    yield sse({"type": "token", "content": chunk.content})

            # ── Tool starting ───────────────────────────────────────────────
            elif kind == "on_tool_start":
                yield sse({
                    "type": "tool_start",
                    "tool": event["name"],
                    "input": event["data"].get("input", {}),
                })

            # ── Tool finished ───────────────────────────────────────────────
            elif kind == "on_tool_end":
                output = event["data"].get("output", "")
                # ToolMessage objects have a .content attribute
                result_text = output.content if hasattr(output, "content") else str(output)
                yield sse({
                    "type": "tool_end",
                    "result": result_text,
                })

            # Small yield to avoid blocking the event loop
            await asyncio.sleep(0)

    except Exception as e:
        yield sse({"type": "error", "message": str(e)})

    yield "data: [DONE]\n\n"


@app.post("/api/health")
async def health():
    return {"status":"ok"}

@app.post("/api/chat",response_model=ChatResponse)
async def react_chat(request:ChatRequest):
    session_id= request.session_id or str(uuid.uuid4())
    
    print(session_id)
    

    # create config for the meory saver
    config = {"configurable": {"thread_id": session_id}}

    result = await graph.ainvoke(
        {"messages": [HumanMessage(content=request.user_response)]},
        config=config
    )
    
    ai_message= result["messages"][-1].content

    return ChatResponse(ai_response=ai_message, session_id=session_id)

# api for streaming result in the ui
@app.post("/api/new-session", response_model=StreamThreadResponse)
async def new_session():
    thread_id= str(uuid.uuid4())

    return StreamThreadResponse(session_id=thread_id)

@app.post("/api/chat-stream")
async def chat_stream(request:StreamChatRequest):
    if not request.user_response.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    return StreamingResponse(stream_agent(request.user_response, request.session_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # disable nginx buffering if behind proxy
        },
        )

@app.get("/", response_class=HTMLResponse)
async def get_home(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request}
    )
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
