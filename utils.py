import re

def clean_code(text):
    if not text:
        return ""
    
    # Remove markdown code blocks if present
    match = re.search(r"```[a-zA-Z0-9_\-\+]*\n(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Fallback if no closing ``` is found but an opening one is
    parts = re.split(r"```[a-zA-Z0-9_\-\+]*\n?", text)
    if len(parts) >= 2:
        return parts[1].strip()
    return text.strip()

def search_error_on_web(error_text):
    if not error_text or len(error_text.strip()) < 5:
        return ""
    try:
        from ddgs import DDGS
        
        # Extract the last substantive line of the error (usually the Exception itself)
        lines = [line.strip() for line in error_text.split('\n') if line.strip()]
        query = lines[-1] if lines else error_text
        
        full_query = f"python {query} stackoverflow or documentation fix"
        
        with DDGS() as ddg:
            results = ddg.text(full_query, region='wt-wt', safesearch='Moderate', max_results=3)
            snippets = [f"- {r.get('title')}: {r.get('body')}" for r in results if r.get('body')]
            
        if not snippets:
            return "Web Search Context: (No relevant results found.)"
            
        return "Web Search Context for this Error:\n" + "\n".join(snippets)
        
    except ImportError:
        return "Web Search Context: (ddgs is not installed. Run `pip install ddgs` to enable live error searching.)"
    except Exception as e:
        return f"Web Search Context: (Failed to search DuckDuckGo - {str(e)})"
