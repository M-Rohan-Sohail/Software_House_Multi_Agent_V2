import re
import json
from llm import llm

def planner_agent(state):
    query = state["messages"][-1].content

    prompt = f"""
You are a senior task planner in a software development company.

Your job is to analyze the user's request and break it into the MINIMUM necessary development subtasks.

Each task must be assigned to ONE of the following specialized agents:
web → builds websites, dashboards, APIs, and user interfaces  
chatbot → designs conversational flows and chatbot interaction logic  
agentic → builds AI systems such as RAG pipelines, autonomous agents, multi-agent workflows  
web_debugger → fixes code errors or bugs specifically in web applications
chatbot_debugger → fixes code errors or bugs specifically in chatbots
agentic_debugger → fixes code errors or bugs specifically in agentic workflows
file_editor → modifies existing code files based on user requests

Task Assignment Guidelines:

1. Only create tasks that are **explicitly required** by the user's request.
2. The domain agents (web, chatbot, agentic) are capable of writing code and returning code implementations themselves.
3. If a task requires creating a new code file, assign the task to the respective domain agent and include a `"filename"` key. CRUCIAL: Always use forward slashes `/` for file paths in the JSON. The system is NOT restricted to `.py` files. You MUST assign the correct extension (`.html`, `.css`, etc.).
4. DIRECTORY PATHS: If the user explicitly specifies a folder, directory, or path to save the files (e.g., "save in Testing" or "save to C:/..."), you MUST prepend that exact path to EVERY `"filename"` you generate. Example: `{{"filename": "C:/path/to/Testing/app.py"}}`. If no path is specified, use relative paths.
5. If a task requires editing an existing file, assign it to the respective domain agent to write the new logic AND include an `"edit": true` flag and `"filename": "..."` key. This tells the system to route the sub-agent's output to the file_editor. Example: {{"agent":"chatbot","task":"add error handling to the chatbot script","filename":"path/to/chatbot.py","edit":true}}
5. MULTI-COMPONENT PROJECTS: If the user requests a system with multiple distinct components (e.g., "a website with a chatbot", "a backend and a frontend"), you MUST append a final subtask to create a unified `main.py` (or `app.py`) entrypoint script. This final task should be assigned to the `web` or `agentic` developer to import and integrate all the previously generated files into one cohesive running product.
6. The **file_editor** agent should generally NOT be assigned directly by you, unless the requested changes are purely generic and outside specific domains. Prefer assigning edits to the domain agents with the `"edit": true` flag.
7. Avoid unnecessary decomposition. Prefer 2–4 tasks maximum, plus the integration script if needed.
8. Do NOT include explanations outside the JSON.

User request:
{query}

Return ONLY valid JSON in this format:

[
  {{"agent":"agentic","task":"implement RAG logic","filename":"rag.py"}},
  {{"agent":"web","task":"build html interface","filename":"index.html"}},
  {{"agent":"web","task":"create main entrypoint combining RAG and web interface","filename":"main.py"}}
]
"""

    response = llm.invoke(prompt)

    cleaned_content = re.sub(r"```(?:json)?\n?(.*?)\n?```", r"\1", response.content, flags=re.DOTALL).strip()
    
    try:
        subtasks = json.loads(cleaned_content)
    except Exception as e:
        print(f"Failed to parse JSON: {e}")
        subtasks = []
    
    state["subtasks"] = subtasks

    return state
