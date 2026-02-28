"""Test Script for the FastAPI base API for Chat Response"""

from fastapi import FastAPI, Request
from pydantic import BaseModel
from simple_react_agent import build_graph
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from langchain_core.messages import AIMessage, HumanMessage
import uuid
from typing import Optional, List
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

app= FastAPI(title="React Agent with Tools")

class ChatRequest(BaseModel):
    user_response:str
    session_id:str|None=None

class ChatResponse(BaseModel):
    ai_response:str
    session_id: str


graph= build_graph()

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