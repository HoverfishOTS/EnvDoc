import sys
import os
import re
import json
import difflib
import argparse
from openai import OpenAI
from google import genai
from google.genai import types
from tools import get_system_context, execute_fix, MCP_TOOLS_SCHEMA

def main():
    parser = argparse.ArgumentParser(
        description="LLM-powered CLI Agent to resolve Linux/WSL dependency errors."
    )
    # Using positional args natively isn't necessary because we are aiming for piped stderr input.
    # We will just parse any flags the user provides.
    parser.add_argument("--debug", action="store_true", help="Enable debug logging.")
    args = parser.parse_args()

    # 1. Ingestion: Check if data is piped via stdin
    if sys.stdin.isatty():
        print("Error: No input detected. Pipe an error log into this tool (e.g. `python script.py 2>&1 | python cli.py`).", file=sys.stderr)
        sys.exit(1)

    print("Reading piped error output...")
    piped_error_log = sys.stdin.read().strip()
    
    if not piped_error_log:
        print("Error log is empty.", file=sys.stderr)
        sys.exit(1)

    print("--------------------------------------------------")
    print("Ingested Error Log:")
    # Show a snippet of what we caught
    print(piped_error_log[:500] + ("..." if len(piped_error_log) > 500 else ""))
    print("--------------------------------------------------")

    if args.debug:
        print("[DEBUG] Fetching system context...")

    system_context = get_system_context()

    # =================================================================
    # RAG Retrieval Phase
    # =================================================================
    print("\n[Orchestrator] Performing RAG match against knowledge base...")
    rag_context = "No historical fix found in knowledge base."
    
    try:
        with open("rag_knowledge_base.json", "r") as f:
            kb = json.load(f)
        
        best_match = None
        highest_ratio = 0.0
        
        for entry in kb:
            # First check for exact substring
            if entry["error_signature"] in piped_error_log:
                best_match = entry
                break
            # Fallback to similarity ratio
            ratio = difflib.SequenceMatcher(None, entry["error_signature"], piped_error_log).ratio()
            if ratio > highest_ratio:
                highest_ratio = ratio
                best_match = entry
                
        if best_match and (best_match["error_signature"] in piped_error_log or highest_ratio > 0.3):
            rag_context = f"Root Cause: {best_match['root_cause']}\nResolution Commands: {best_match['resolution_commands']}"
            print(f"[Orchestrator] RAG match found: {best_match['error_id']}")
        else:
            print("[Orchestrator] No strong RAG match found.")
    except Exception as e:
        print(f"[Orchestrator] Failed to load RAG knowledge base: {e}")

    # =================================================================
    # LLM Inference API Call
    # =================================================================
    print("[Orchestrator] Sending payload to LLM...")
    
    USE_GEMINI = False
    
    system_instruction = (
        "You are the Environment Doctor, an expert agent solving Linux/WSL dependency errors. "
        "Analyze the user's error log and system context to identify the issue. "
        "You MUST invoke the execute_fix tool to propose a resolving shell command. "
        "Historical fixes may be provided in the RAG Context."
    )
    
    prompt = (
        f"System Context:\n{system_context}\n\n"
        f"Error Log:\n{piped_error_log}\n\n"
        f"RAG Context (Known Fixes):\n{rag_context}"
    )

    if USE_GEMINI:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key and os.path.exists(".env"):
            with open(".env") as f:
                for line in f:
                    if line.startswith("GEMINI_API_KEY"):
                        api_key = line.split("=", 1)[1].strip()
                        break
        if not api_key:
            print("Error: GEMINI_API_KEY not set in environment or .env file.")
            sys.exit(1)
            
        client = genai.Client(api_key=api_key)
        
        try:
            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                tools=[execute_fix],
                thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.HIGH)
            )
            
            response = client.models.generate_content(
                model="gemini-3.1-flash-lite-preview",
                contents=prompt,
                config=config
            )
            
            if response.function_calls:
                for call in response.function_calls:
                    if call.name == "execute_fix":
                        print("[Orchestrator] LLM invoked 'execute_fix' tool.")
                        print("--------------------------------------------------")
                        
                        # Extract command argument
                        args_dict = call.args if isinstance(call.args, dict) else dict(call.args)
                        suggested_command = args_dict.get("command", "")
                        
                        execution_result = execute_fix(suggested_command)
                        
                        print("\n--------------------------------------------------")
                        print("Execution Result Pipeline Feedback:")
                        print(execution_result)
                        print("--------------------------------------------------")
            elif response.text:
                print(f"[Orchestrator] Agent Message: {response.text}")
                    
        except Exception as e:
            print(f"[Orchestrator] LLM execution failed: {e}")
    else:
        try:
            client = OpenAI(base_url="http://100.120.159.99:8001/v1", api_key="sk-local")
            
            messages = [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ]
            
            filtered_tools = [t for t in MCP_TOOLS_SCHEMA if t["function"]["name"] == "execute_fix"]
            
            response = client.chat.completions.create(
                model="glm-4.5-air",
                messages=messages,
                tools=filtered_tools
            )
            
            message = response.choices[0].message
            if getattr(message, 'tool_calls', None):
                for call in message.tool_calls:
                    if call.function.name == "execute_fix":
                        print("[Orchestrator] LLM invoked 'execute_fix' tool.")
                        print("--------------------------------------------------")
                        
                        args_dict = json.loads(call.function.arguments)
                        suggested_command = args_dict.get("command", "")
                        
                        execution_result = execute_fix(suggested_command)
                        
                        print("\n--------------------------------------------------")
                        print("Execution Result Pipeline Feedback:")
                        print(execution_result)
                        print("--------------------------------------------------")
            elif message.content:
                if "<tool_call>execute_fix" in message.content or ("execute_fix" in message.content and "<arg_value>" in message.content):
                    print("[Orchestrator] LLM invoked 'execute_fix' tool (XML fallback).")
                    print("--------------------------------------------------")
                    
                    match = re.search(r"<arg_value>(.*?)</arg_value>", message.content, re.DOTALL)
                    if match:
                        suggested_command = match.group(1).strip()
                        execution_result = execute_fix(suggested_command)
                        
                        print("\n--------------------------------------------------")
                        print("Execution Result Pipeline Feedback:")
                        print(execution_result)
                        print("--------------------------------------------------")
                    else:
                        print(f"[Orchestrator] Agent Message: {message.content}")
                else:
                    print(f"[Orchestrator] Agent Message: {message.content}")
        except Exception as e:
            print(f"[Orchestrator] LLM execution failed: {e}")

if __name__ == "__main__":
    main()
