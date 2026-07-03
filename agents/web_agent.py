from llm import llm
from utils import clean_code
import os

def web_agent(state):
    query = state.get("task", "")
    messages = state.get("messages", [])
    filename = state.get("filename", "")
    is_edit = state.get("edit", False)
    
    conversation_history = "\n".join([f"{m.type}: {m.content}" for m in messages[-5:]])
    
    existing_code = ""
    if is_edit and filename and os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            existing_code = f.read()
    project_context = state.get("project_context", {})
    context_str = "\n".join([f"--- {fname} ---\n{code}" for fname, code in project_context.items()]) if project_context else "None"
    
    prompt = f"""
You are a professional web developer responsible for building web interfaces, APIs, and dashboards.

You must follow a STRICT TWO-PHASE WORKFLOW:

Phase 1 (Planning & Information Gathering):
Analyze the user's request. Identify the project's core purpose.
CRITICAL RULES FOR ASKING QUESTIONS:
- Do NOT ask questions if the user has provided the main purpose (e.g., "build a login page" or "make a dashboard").
- ALWAYS fallback to the following DEFAULT PARAMETERS unless the user explicitly requests otherwise:
  * Backend: Python with Flask
  * Frontend: HTML/CSS/JS (Vanilla or simple Bootstrap)
  * Deployment: Local server
- INLINE COMMENTING: If this is an EDIT task, you MUST explicitly add an inline comment (e.g. # [AI UPDATE]: <description>) directly above any lines of code you modify or add.
- ONLY ask questions if the request is completely fundamentally vague (e.g., "build a web app" with no details).
- If you MUST ask questions, prefix your response exactly with "QUESTIONS:" and DO NOT write code yet.

Phase 2 (Coding):
If the core purpose is clear, IMMEDIATELY proceed to Phase 2.
First, output a brief Development Plan.
Then, generate the COMPLETE, EXECUTABLE code for the web project using the default parameters (or user-specified ones).
If this is an EDIT task, output the appropriate code modifications or the updated code block.

CRITICAL INSTRUCTION FOR ENVIRONMENT & USER-SIDE ERRORS: 
If the user's issue is a missing dependency or module (e.g., ModuleNotFoundError), DO NOT modify the codebase to add `try/except ImportError` shims or wrapper logic. Instead, explicitly output the installation instructions in your plan and return the EXACT original code unchanged!

---
Task Metadata:
- Filename targeted: {filename}
- Is Edit Task: {is_edit}

Previously Generated Files in this Project Context (Use these to import functions/classes if needed):
{context_str}

User's specific task:
{query}

Recent conversation context:
{conversation_history}

Existing Code (if edit task):
{existing_code}
---
"""
    response = llm.invoke(prompt)
    content = response.content
    
    if content.strip().upper().startswith("QUESTIONS:"):
        state["generated_code"] = ""
        state["result"] = content
    else:
        state["generated_code"] = clean_code(content)
        state["result"] = f"Web Agent Output:\n\n{content}"
        
    return state
