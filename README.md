# Environment Doctor CLI

An autonomous, LLM-powered CLI agent designed to diagnose and resolve notoriously difficult Linux, WSL, CUDA, and PyTorch dependency errors.

By piping your failing script's error logs directly into the agent, it leverages a robust Retrieval-Augmented Generation (RAG) knowledge base, gathers your hardware state, and securely proposes resolving shell commands (like missing `apt-get` packages or `pip` wheels) using a Human-in-the-Loop tool pipeline.

---

## Key Features

* **Dual LLM Routing**: 
  * Powered by `gemini-3.1-flash-lite-preview` (using advanced `ThinkingConfig` routing).
  * Seamlessly toggles to an OpenAI-compatible private Tailnet model (`GLM 4.5 Air`) via the `USE_GEMINI` flag in `cli.py`.
* **Human-in-the-Loop Execution**: Implements Model Context Protocol (MCP) compatible tooling. Proposed `bash` commands pause execution and request interactive `[Y/n]` approval, gracefully bypassing standard input pipes by natively querying `/dev/tty`.
* **Offline RAG Knowledge Base**: Uses Python's native `difflib` to perform lightweight, localized similarity checks against `rag_knowledge_base.json`—a highly curated database of common PyTorch/CUDA failures scraped directly from GitHub Issues, StackOverflow, and PyTorch Discourse APIs.
* **Resilient Parsing**: Incorporates regex fallback parsing to gracefully extract XML-style `<tool_call>` arguments if the orchestrating model deviates from strict JSON schema formatting.

---

## Setup & Installation

### 1. Prerequisites
Ensure you have Python 3.10+ installed.

### 2. Install Dependencies
```bash
pip install google-genai openai
```

### 3. Environment Variables
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

---

## Usage

To use the Environment Doctor, simply pipe `stderr` (or combined `stdout/stderr`) from a failing Python script directly into `cli.py`:

```bash
# Example: Running a script that throws a libcusparse.so.11 missing error
python train_model.py 2>&1 | python cli.py
```

### Execution Flow:
1. **Ingestion**: `cli.py` reads the crash log from `stdin`.
2. **System Context**: The agent runs internal `subprocess` checks (like `nvidia-smi` and `cat /etc/os-release`) to understand your machine's state.
3. **Retrieval**: Performs a similarity search against the RAG database to identify known root causes and fixes.
4. **Orchestration**: The LLM analyzes the logs and context.
5. **Tool Execution**: The LLM invokes the `execute_fix` tool. The terminal halts and asks:
   `Execute this fix? [Y/n]:`
6. **Resolution**: If approved, the fix runs directly in your active shell!

---

## Project Structure

* `cli.py` - The core ingestion, RAG matching, and dual LLM orchestrator.
* `tools.py` - Contains the Python execution functions and JSON MCP Schema for `get_system_context` and `execute_fix`.
* `rag_knowledge_base.json` - The curated target database mapping error signatures to OS-level fixes.
* `fetch_data.py` - The API aggregator used to originally seed the RAG JSON.
* `tests/` - Contains sample scripts (`test_rag.py`, `test_llm.py`) used to generate mocked failure logs.
