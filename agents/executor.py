import os
import sys
import subprocess
from .web_agent import web_agent
from .chatbot_agent import chatbot_agent
from .agentic_agent import agentic_agent
from .file_editor import file_editor
from .web_debugger_agent import web_debugger_agent
from .chatbot_debugger_agent import chatbot_debugger_agent
from .agentic_debugger_agent import agentic_debugger_agent

def check_and_debug(agent, filename, current_code):
    if not agent or "debugger" in agent or agent == "file_editor":
        return current_code, ""
        
    max_local_retries = 3
    retries = 0
    final_explanation = ""
    use_web_search = False
    
    while retries <= max_local_retries:
        try:
            # Run the file with a 3-second timeout
            result = subprocess.run([sys.executable, filename], capture_output=True, text=True, timeout=3)
            
            if result.returncode != 0 and result.stderr:
                error_output = result.stderr
                
                if retries == max_local_retries:
                    use_web_search = True
                    print(f"\n[Debugger] Live error persists after {max_local_retries} local attempts! Falling back to Web Search (Attempt {retries+1})...")
                else:
                    print(f"\n[Debugger] Live error detected in {filename} by {agent}! Attempting auto-fix ({retries+1}/{max_local_retries})...")
                
                debugger_state = {
                    "task": f"Fix this live error:\n{error_output}",
                    "filename": filename,
                    "messages": [],
                    "is_live_check": True,
                    "use_web_search": use_web_search
                }
                
                # Route to correct counter-debugger
                if agent == "web":
                    debug_out = web_debugger_agent(debugger_state)
                elif agent == "chatbot":
                    debug_out = chatbot_debugger_agent(debugger_state)
                elif agent == "agentic":
                    debug_out = agentic_debugger_agent(debugger_state)
                else:
                    return current_code, final_explanation
                    
                fixed_code = debug_out.get("generated_code", "")
                explanation = debug_out.get("result", "")
                
                if fixed_code:
                    if fixed_code.strip() == current_code.strip():
                        print(f"[Debugger] Code unchanged. Likely a user-side environment error.")
                        print(f"\n[Debugger Instructions]:\n{explanation}\n")
                        final_explanation = explanation
                        break
                        
                    current_code = fixed_code
                    final_explanation = explanation
                    # Rewrite the fixed code for preview and next loop test
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(current_code)
                    retries += 1
                else:
                    # Debugger couldn't generate code
                    break
            else:
                # No execution error!
                if retries > 0:
                    status_text = "local methods" if not use_web_search else "web search fallback"
                    print(f"[Debugger] Error successfully resolved in background using {status_text} after {retries} attempts!")
                break
                
        except subprocess.TimeoutExpired:
            # Expected if the script launches a server or waits for input
            break
        except Exception as e:
            break
            
    if retries > max_local_retries:
        print(f"[Debugger] Max retries reached including web fallback. Presenting best attempt.")
        
    return current_code, final_explanation

def executor_agent(state):
    results = []

    for idx, task in enumerate(state.get("subtasks", []), start=1):
        agent = task.get("agent")
        description = task.get("task", "")
        filename = task.get("filename", "")
        is_edit = task.get("edit", False)

        temp_state = {
            "messages": state.get("messages", []),
            "task": description,
            "filename": filename,
            "edit": is_edit,
            "result": "",
            "generated_code": "",
            "project_context": state.get("project_context", {})
        }

        # Initialize project_context if missing
        if "project_context" not in state:
            state["project_context"] = {}

        # ------------------ ROUTING TO DOMAIN AGENTS ------------------
        out = {}
        if agent == "web":
            out = web_agent(temp_state)
        elif agent == "chatbot":
            out = chatbot_agent(temp_state)
        elif agent == "agentic":
            out = agentic_agent(temp_state)
        elif agent == "web_debugger":
            out = web_debugger_agent(temp_state)
        elif agent == "chatbot_debugger":
            out = chatbot_debugger_agent(temp_state)
        elif agent == "agentic_debugger":
            out = agentic_debugger_agent(temp_state)
        elif agent == "file_editor":
            # Direct file editor bypass (rarely assigned directly by planner but possible)
            out = file_editor(temp_state)
        else:
            continue

        result_text = out.get("result", "")
        code_str = out.get("generated_code", "")

        # If it's a question from Phase 1, return it directly to the user
        if result_text.strip().upper().startswith("QUESTIONS:"):
            results.append(result_text)
            continue
            
        # If the domain agent generated code
        if code_str:
            if is_edit:
                # Flow for editing an existing file
                # Pass the generated code to file_editor to intelligently apply it
                edit_state = {
                    "task": f"Apply the following modifications intelligently:\n{code_str}",
                    "filename": filename,
                }
                edit_out = file_editor(edit_state)
                final_code = edit_out.get("generated_code", "")
                
                if final_code:
                    original_code = None
                    if os.path.exists(filename):
                        try:
                            with open(filename, "r", encoding="utf-8") as f:
                                original_code = f.read()
                        except Exception:
                            pass

                    # Write new code immediately for IDE preview
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(final_code)

                    # --- Live Debugger Check ---
                    final_code, explanation = check_and_debug(agent, filename, final_code)
                    if explanation:
                        print(f"\n[Debugger Explanation & Instructions]:\n{explanation}\n")
                        results.append(f"[Debugger Explanation]:\n{explanation}")

                    if original_code is not None and final_code.strip() == original_code.strip():
                        print(f"\n[System] No changes were made to {filename}.")
                        results.append(f"No changes were made to {filename}.")
                        with open(filename, "w", encoding="utf-8") as f:
                            f.write(original_code)
                    else:
                        print("\n" + "="*60)
                        print(f"PROPOSED UPDATE FOR: {filename} (Written to file)")
                        print("="*60)
                        print(final_code)
                        print("="*60)
                        
                        user_input = input(f"Do you want to accept these changes for {filename}? (accept/reject): ").strip().lower()
                        
                        if user_input == "accept":
                            results.append(edit_out.get("result", ""))
                            # Save to context Sync
                            state["project_context"][filename] = final_code
                            
                            if filename.endswith(".py"):
                                print(f"\n[System] Executing {filename} interactively...\n")
                                try:
                                    subprocess.run([sys.executable, filename])
                                except Exception as e:
                                    print(f"\n[Error during execution]: {e}")
                            else:
                                print(f"\n[System] Saving {filename}. (Execution skipped for non-python file)\n")
                                
                        else:
                            print(f"Changes for {filename} rejected by user. Reverting...")
                            if original_code is not None:
                                with open(filename, "w", encoding="utf-8") as f:
                                    f.write(original_code)
                            else:
                                if os.path.exists(filename):
                                    os.remove(filename)
                            results.append(f"User rejected changes for {filename}. Reverted.")
                else:
                    results.append(edit_out.get("result", "Error: File editor returned no code."))
            else:
                # Flow for creating a new file
                if not filename:
                    filename = f"task_{idx}.py"
                
                # Check and create directory if it doesn't exist
                dir_name = os.path.dirname(filename)
                if dir_name:
                    os.makedirs(dir_name, exist_ok=True)
                    
                original_code = None
                if os.path.exists(filename):
                    try:
                        with open(filename, "r", encoding="utf-8") as f:
                            original_code = f.read()
                    except Exception:
                        pass
                    
                # Write new code immediately for IDE preview
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(code_str)

                # --- Live Debugger Check ---
                code_str, explanation = check_and_debug(agent, filename, code_str)
                if explanation:
                    print(f"\n[Debugger Explanation & Instructions]:\n{explanation}\n")
                    results.append(f"[Debugger Explanation]:\n{explanation}")

                if original_code is not None and code_str.strip() == original_code.strip():
                    print(f"\n[System] No actual changes were generated for {filename}.")
                    results.append(f"No changes generated for {filename}.")
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(original_code)
                else:
                    print("\n" + "="*60)
                    print(f"PROPOSED CODE FOR NEW FILE: {filename} (Written to file)")
                    print("="*60)
                    print(code_str)
                    print("="*60)
                    
                    user_input = input(f"Do you want to accept and save {filename}? (accept/reject): ").strip().lower()
                    
                    if user_input == "accept":
                        results.append(result_text + f"\n[System: File '{filename}' created and saved.]")
                        # Save to context Sync
                        state["project_context"][filename] = code_str
                        
                        if filename.endswith(".py"):
                            print(f"\n[System] Executing {filename} interactively...\n")
                            try:
                                subprocess.run([sys.executable, filename])
                            except Exception as e:
                                print(f"\n[Error during execution]: {e}")
                        else:
                            print(f"\n[System] Created {filename}. (Execution skipped for non-python file)\n")
                            
                    else:
                        print(f"Creation/Update of {filename} rejected by user. Reverting...")
                        if original_code is not None:
                            with open(filename, "w", encoding="utf-8") as f:
                                f.write(original_code)
                        else:
                            if os.path.exists(filename):
                                os.remove(filename)
                        results.append(f"User rejected changes for {filename}.")
        else:
            if result_text:
                results.append(result_text)

    state["result"] = "\n\n".join(results)
    return state
