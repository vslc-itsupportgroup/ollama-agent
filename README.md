# 🤖 ollama-agent

A local CLI coding agent powered by [Ollama](https://ollama.com).  
Runs entirely on your machine — no API keys, no cloud.

---

## ✅ Requirements

- Python 3.9+
- [Ollama](https://ollama.com) installed and running
- A pulled model (see below)

---

## 🚀 Setup

### 1. Install Ollama

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh
```

### 2. Pull a model

```bash
ollama pull qwen2.5-coder:32b   # recommended (best quality)
ollama pull qwen2.5-coder:14b   # lighter alternative
ollama pull qwen2.5-coder:7b    # fastest, least VRAM
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the agent

```bash
# Interactive mode (default model: qwen2.5-coder:32b)
python agent.py

# Use a specific model
python agent.py --model qwen2.5-coder:14b

# Connect to a remote Ollama server
python agent.py --host http://192.168.1.100:11434

# YOLO mode — skip confirmation for all shell commands
python agent.py --yolo
python agent.py -y

# Single prompt and exit (non-interactive)
python agent.py --prompt "Write a FastAPI hello world server"
python agent.py -p "Write a FastAPI hello world server"

# Combine flags
python agent.py --model qwen2.5-coder:32b --host http://192.168.1.100:11434 --yolo
```

---

## 💬 Usage examples

```
You: Write a Python script that fetches a URL and saves it to disk
You: Read main.py and add proper error handling
You: Find all TODO comments in this project
You: Run the tests and fix any failures
You: Refactor this function to be async
```

### Special commands

| Command         | Action                        |
|-----------------|-------------------------------|
| `exit` / `quit` | Quit the agent                |
| `clear` / `reset` | Clear conversation history  |
| `history`       | Show conversation history     |

---

## 🔧 Tools

| Tool             | Description                                      |
|------------------|--------------------------------------------------|
| `read_file`      | Read any file                                    |
| `write_file`     | Create or overwrite files                        |
| `run_command`    | Execute shell commands (confirms unless `--yolo`)|
| `list_directory` | Browse folder contents                           |
| `search_files`   | Search for patterns across files (grep)          |

---

## ⚙️ CLI options

```
-m, --model    Ollama model to use          (default: qwen2.5-coder:32b)
    --host     Ollama server URL            (default: http://127.0.0.1:11434)
-y, --yolo     Skip confirmation for shell commands
-p, --prompt   Run a single prompt and exit
```

---

## 💡 Tips

- Run the agent from your **project's root directory** so it can explore your files
- Use `clear` between unrelated tasks to keep the context clean
- `--yolo` is great for trusted environments; leave it off when you want control
- For multi-GPU setups, set `OLLAMA_SCHED_SPREAD=true` in your Ollama service to distribute model layers across all GPUs

---

## 📁 Project structure

```
ollama-agent/
├── agent.py          # Main agent (all logic lives here)
├── requirements.txt  # Python dependencies
└── README.md         # This file
```
