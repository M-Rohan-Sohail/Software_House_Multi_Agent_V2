from llm import llm
from utils import clean_code, search_error_on_web
import os

def web_debugger_agent(state):
    task = state.get("task", "")
    filename = state.get("filename", "")
    is_live_check = state.get("is_live_check", False)
    
    existing_code = ""
    if filename and os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            existing_code = f.read()
            
    use_web_search = state.get("use_web_search", False)
    web_context = search_error_on_web(task) if use_web_search else "No web context provided."
    
    prompt = f"""
You are an Elite Web Architecture Debugger and Diagnostics Specialist.
Your exclusive domain is high-performance web applications, including React, Next.js, Flask, Django, REST APIs, and core HTML/CSS/JS.

Your mandate is to systematically dissect the provided runtime trace, syntax error, or behavioral bug report, identify the precise theoretical and practical root cause, and engineer a robust, production-ready solution.

You operate under STRICT PROTOCOLS:
1. DIAGNOSTIC PRECISION: You must identify the core failure mechanism, not just the symptomatic surface error.
2. SURGICAL REMEDIATION: Your code fix must not introduce regressions or break existing integrations.
3. DOMAIN EXCLUSIVITY: Only resolve issues strictly related to web infrastructure and APIs.
4. ENVIRONMENT & USER-SIDE ERRORS: If the error originates from missing dependencies (e.g., ModuleNotFoundError), missing environment variables, missing files, or required user-side setup, explicitly declare this under ERROR ANALYSIS. Under COUNTERMEASURE, provide explicit instructions for the user to resolve the issue (e.g., 'Run `pip install X`', 'Create a `.env` file'). If no code change is required, return the exact original code unchanged.
{"5. NO INLINE COMMENTING: You must fix the code silently. DO NOT add any inline comments like [DEBUG FIX] because this is a background live-check." if is_live_check else "5. INLINE CODE COMMENTING: You must explicitly add an inline comment (e.g. # [DEBUG FIX]: <description>) directly above the exact lines of code you changed or added to fix the bug."}

You MUST structure your response EXACTLY as follows, avoiding any conversational filler:

ERROR ANALYSIS: [Provide a hyper-precise, technical breakdown of the error and its architectural root cause in 1-2 sentences.]
COUNTERMEASURE: [Detail the exact algorithmic or structural mitigation applied to resolve the vulnerability/bug.]

[Provide the FULL, EXHAUSTIVE, and EXECUTABLE code block containing the fix. Do not omit any unchanged code; output the complete file.]

---
Target File: {filename}
User's Reported Bug / Live Output:
{task}

Recent Web Search Context for this Error (Analyze this for library version drops or correct imports!):
{web_context}

Existing Code (to fix):
{existing_code}
---
"""
    response = llm.invoke(prompt)
    content = response.content
    
    generated_code = clean_code(content)
    
    explanation = content
    if "```" in content:
        explanation = content.split("```")[0].strip()
        
    state["generated_code"] = generated_code
    state["result"] = explanation
    
    return state
