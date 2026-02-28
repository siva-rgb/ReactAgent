import os
from typing import Annotated, Dict, List, Optional
from langgraph.graph import StateGraph,END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from pydantic import BaseModel,Field
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from dotenv import load_dotenv
import wikipedia
import uuid
import asyncio
load_dotenv()

# import the artifact for the llm to use
token= os.getenv("MODEL_API_KEY")
endpoint = "https://models.github.ai/inference"
model_name = "openai/gpt-4o"

# create state 
class AgentState(BaseModel):
    messages: Annotated[List[BaseMessage],add_messages] = Field(default_factory=list)

#tools for the react agent
@tool
def calulator_tool(expression:str):
    """Name: calculator tool
    description: take an mathemetical expression and calulate the output
    input: str
    output: str
    """
    try:
        return str(eval(expression))
    except Exception as e:
        return f"Error {str(e)}"

@tool
def wikipedia_tool(query:str):
    """
    Name: Wikipedia
    description: knowledge function for the query from wikipedia
    input: str
    output: str
    """
    try:

        return wikipedia.summary(query)
    except Exception as e:
        return f"Error: {e}"

tool_list=[wikipedia_tool,calulator_tool]

# function to establish connection 
def build_llm(tools):
    llm= ChatOpenAI(api_key=token,
                    base_url=endpoint,
                    model=model_name).bind_tools(tools)
    
    return llm

## Node
llm= build_llm(tool_list)
#chat node
async def chat_node(state: AgentState):
    # get response from user message
    response= await llm.ainvoke(state.messages)
    return {"messages": [response]}

# tool node
tool_node= ToolNode(tool_list)

# conditional gate for the llm to deside if needs to make tool call
def node_gate(state:AgentState):
    """If LLM is is doing tool call go to tool node else go to END"""
    last_message = state.messages[-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    else:
        return "__end__"
def build_graph():

    grap_workflow= StateGraph(AgentState)

    grap_workflow.add_node("chat",chat_node)
    grap_workflow.add_node("tools",tool_node)

    grap_workflow.set_entry_point("chat")
    grap_workflow.add_conditional_edges("chat"
                                        , node_gate, 
                                        {
                                            "tools":"tools",
                                            "__end__":END
                                        })
    grap_workflow.add_edge("tools","chat")

    checkpoint_memory= MemorySaver()
    graph= grap_workflow.compile(checkpointer=checkpoint_memory)

    return graph

async def stream_response(graph, user_input:str, config: dict):
    """
    Streams the agent response token-by-token using astream_events (v2).

    Event types we handle:
      - on_chat_model_stream  → print each token chunk as it arrives
      - on_tool_start         → show which tool is being called
      - on_tool_end           → show the tool result
    """
    print("\nAssistant: ", end="", flush=True)

    async for event in graph.astream_events(
        {"messages": [HumanMessage(content=user_input)]},
        config=config,
        version="v2",           # use the stable v2 event schema
    ):
        kind = event["event"]

        # ── Token-by-token LLM output ──────────────────────────────────────
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            # Only print text tokens; skip tool-call argument chunks
            if chunk.content:
                print(chunk.content, end="", flush=True)

        # ── Tool call started ──────────────────────────────────────────────
        elif kind == "on_tool_start":
            tool_name = event["name"]
            tool_input = event["data"].get("input", {})
            print(f"\n\n[🔧 Calling tool: {tool_name}]")
            print(f"   Input: {tool_input}")
            print("   Running...", flush=True)

        # ── Tool call finished ─────────────────────────────────────────────
        elif kind == "on_tool_end":
            tool_name = event["name"]
            tool_output = event["data"].get("output", "")
            # Truncate long outputs (e.g. full Wikipedia articles)
            preview = str(tool_output)
            if len(preview) > 300:
                preview = preview[:300] + "…"
            print(f"   Result ({tool_name}): {preview}\n")
            print("\nAssistant: ", end="", flush=True)

    print()  # newline after streaming finishes


async def run_graph():
    graph= build_graph()
    print(graph.get_graph().print_ascii())
    print("Enter Exit to quit from caht Assistant")
    thread_id= str(uuid.uuid4())
    config= {"configurable": {"thread_id":thread_id}}
    while True:
        user_input= input("Enter Your Input: ")

        if user_input.lower() == "exit":
            break
        # response=await graph.ainvoke(
        #     {"messages":[HumanMessage(content=user_input)]},
        #     config=config)
        
        # print(response["messages"][-1].content)

        await stream_response(graph, user_input, config)

if __name__=="__main__":
    asyncio.run(run_graph())


    
        
