import os
import subprocess
import json

def get_system_context() -> str:
    """
    Executes lightweight shell commands to gather OS and hardware context.
    Provides the LLM orchestrator with necessary execution state.
    """
    context = {}
    
    # Attempt to grab OS release info
    try:
        if os.name == 'posix':
            result = subprocess.run(["cat", "/etc/os-release"], capture_output=True, text=True)
            context["os_release"] = result.stdout.strip()
        else:
            context["os_release"] = f"Unsupported OS: {os.name}"
    except Exception as e:
        context["os_release"] = f"Error fetching OS info: {str(e)}"
        
    # Attempt to grab CUDA/NVIDIA info
    try:
        result = subprocess.run(["nvidia-smi"], capture_output=True, text=True)
        if result.returncode == 0:
            context["nvidia_smi"] = result.stdout.strip()
    except:
        context["nvidia_smi"] = "nvidia-smi not found or not executing."

    return json.dumps(context, indent=2)

def execute_fix(command: str) -> str:
    """
    Given a shell command from the LLM, securely prompt the user for permission,
    and execute it if approved. Return the stdout/stderr or cancellation message.
    """
    print(f"\n[LLM Proposed Fix]: {command}")
    
    # When stdin is piped, we must explicitly read from the terminal (/dev/tty on Linux)
    # to prompt the user, otherwise input() will read EOF from the piped stream.
    answer = "n"
    try:
        if os.name == 'posix' and not os.isatty(0):
            with open("/dev/tty") as tty:
                print("Execute this fix? [Y/n]: ", end="", flush=True)
                answer = tty.readline().strip().lower()
        else:
            answer = input("Execute this fix? [Y/n]: ").strip().lower()
    except Exception as e:
        return f"Could not open interactive prompt: {str(e)}"

    if answer in ['y', 'yes', '']:
        print(f"Executing: {command} ...\n")
        try:
            # We use shell=True here specifically because LLMs often generate compound
            # commands (e.g. `apt-get update && apt-get install`).
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            output = f"Exit Code: {result.returncode}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
            return output
        except Exception as e:
            return f"Execution failed with local exception: {str(e)}"
    else:
        return "User rejected the execution of this command."


# ==========================================
# MCP Schema Definitions
# ==========================================
# These dictionaries represent the JSON schema definitions of the tools,
# which can be fed directly to an LLM orchestrator implementing the 
# Model Context Protocol natively.

MCP_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_system_context",
            "description": "Retrieves the user's OS version, hardware state, and environment properties (like CUDA availability). Use this to verify system architecture before resolving OS errors.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "execute_fix",
            "description": "Propose an executable command script or pip/apt-get fix to the user. This will securely pause the terminal and require explicit human-in-the-loop approval before executing.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The exact shell command script to run. Ensure command logic is safe."
                    }
                },
                "required": ["command"]
            }
        }
    }
]
