#!/usr/bin/env python3
"""
ollama-agent — a local CLI coding agent powered by Ollama
"""

import os
import sys
import json
import subprocess
import argparse
from pathlib import Path

try:
    import ollama
except ImportError:
    print("Error: ollama package not found. Run: pip install ollama")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.prompt import Prompt, Confirm
    from rich.theme import Theme
except ImportError:
    print("Error: rich package not found. Run: pip install rich")
    sys.exit(1)

# ── Theme ──────────────────────────────────────────────────────────────────────

custom_theme = Theme({
    "agent":   "bold cyan",
    "tool":    "bold yellow",
    "success": "bold green",
    "error":   "bold red",
    "info":    "dim white",
    "user":    "bold white",
})

console = Console(theme=custom_theme)

# ── Tool definitions ───────────────────────────────────────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file at the given path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to read"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file, creating it or overwriting it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path":    {"type": "string", "description": "Path to the file to write"},
                    "content": {"type": "string", "description": "Content to write to the file"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command and return its output. Use for running scripts, installing packages, compiling code, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to run"},
                    "cwd":     {"type": "string", "description": "Working directory (optional)"}
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List the contents of a directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path to list (default: current directory)"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for a text pattern across files in a directory (like grep).",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern":   {"type": "string", "description": "Text or regex pattern to search for"},
                    "directory": {"type": "string", "description": "Directory to search in (default: current)"},
                    "extension": {"type": "string", "description": "File extension filter e.g. '.py' (optional)"}
                },
                "required": ["pattern"]
            }
        }
    }
]

# ── Tool implementations ───────────────────────────────────────────────────────

def tool_read_file(path: str) -> str:
    try:
        content = Path(path).read_text(encoding="utf-8")
        return content if content else "(empty file)"
    except FileNotFoundError:
        return f"Error: File not found: {path}"
    except Exception as e:
        return f"Error reading file: {e}"


def tool_write_file(path: str, content: str) -> str:
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Successfully wrote {len(content)} characters to {path}"
    except Exception as e:
        return f"Error writing file: {e}"


def tool_run_command(command: str, cwd: str = None, yolo: bool = False) -> str:
    if not yolo:
        console.print(f"\n[tool]⚡ Agent wants to run:[/tool]")
        console.print(Panel(command, style="yellow", expand=False))
        if not Confirm.ask("[yellow]Allow?[/yellow]", default=True):
            return "Command cancelled by user."
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=60
        )
        output = ""
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}"
        if not output:
            output = f"(command exited with code {result.returncode})"
        return output
    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 60 seconds."
    except Exception as e:
        return f"Error running command: {e}"


def tool_list_directory(path: str = ".") -> str:
    try:
        p = Path(path)
        if not p.exists():
            return f"Error: Path does not exist: {path}"
        entries = sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name))
        lines = []
        for entry in entries:
            icon = "📁" if entry.is_dir() else "📄"
            size = f"  ({entry.stat().st_size:,} bytes)" if entry.is_file() else ""
            lines.append(f"{icon} {entry.name}{size}")
        return "\n".join(lines) if lines else "(empty directory)"
    except Exception as e:
        return f"Error listing directory: {e}"


def tool_search_files(pattern: str, directory: str = ".", extension: str = None) -> str:
    try:
        cmd = ["grep", "-rn", pattern, directory]
        if extension:
            cmd += ["--include", f"*{extension}"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        output = result.stdout.strip()
        return output if output else f"No matches found for '{pattern}'"
    except Exception as e:
        return f"Error searching files: {e}"


# ── Tool dispatcher ────────────────────────────────────────────────────────────

def dispatch_tool(name: str, args: dict, yolo: bool = False) -> str:
    console.print(f"\n[tool]🔧 Tool call:[/tool] [bold]{name}[/bold]", highlight=False)

    if name == "read_file":
        result = tool_read_file(**args)
    elif name == "write_file":
        console.print(f"   [info]→ Writing to:[/info] {args.get('path')}")
        result = tool_write_file(**args)
    elif name == "run_command":
        result = tool_run_command(yolo=yolo, **args)
    elif name == "list_directory":
        result = tool_list_directory(**args)
    elif name == "search_files":
        result = tool_search_files(**args)
    else:
        result = f"Unknown tool: {name}"

    preview = result[:200] + "..." if len(result) > 200 else result
    console.print(f"   [info]→ Result:[/info] {preview}", highlight=False)
    return result


# ── Agent loop ─────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert coding agent running locally via Ollama. You help users with programming tasks.

You have access to these tools:
- read_file: read any file
- write_file: create or overwrite files
- run_command: execute shell commands (user will be prompted to confirm unless YOLO mode is on)
- list_directory: browse folder contents
- search_files: grep across files

Guidelines:
- Be proactive: use tools to explore the codebase before making changes
- Always read a file before editing it
- Write clean, well-commented code
- After writing code, offer to run it or explain next steps
- Be concise in explanations unless asked to elaborate
"""


def run_agent(user_message: str, model: str, history: list, host: str, yolo: bool = False) -> str:
    """Run one turn of the agent loop. Returns the final response text."""

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += history
    messages.append({"role": "user", "content": user_message})

    client = ollama.Client(host=host)
    max_tool_rounds = 10

    for _ in range(max_tool_rounds):
        with console.status("[agent]🤖 Thinking...[/agent]", spinner="dots"):
            try:
                response = client.chat(
                    model=model,
                    messages=messages,
                    tools=TOOLS,
                )
            except Exception as e:
                return (
                    f"Error communicating with Ollama: {e}\n\n"
                    f"Make sure Ollama is running and the model is pulled:\n"
                    f"  ollama pull {model}"
                )

        msg = response.message
        messages.append({
            "role": msg.role,
            "content": msg.content or "",
            "tool_calls": [
                {"function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in (msg.tool_calls or [])
            ]
        })

        # No tool calls → final answer
        if not msg.tool_calls:
            return msg.content or ""

        # Execute each tool call
        for tool_call in msg.tool_calls:
            fn_name = tool_call.function.name
            fn_args = tool_call.function.arguments
            if isinstance(fn_args, str):
                try:
                    fn_args = json.loads(fn_args)
                except json.JSONDecodeError:
                    fn_args = {}

            result = dispatch_tool(fn_name, fn_args, yolo=yolo)
            messages.append({"role": "tool", "content": result})

    return "Max tool rounds reached. The agent could not complete the task."


# ── CLI ────────────────────────────────────────────────────────────────────────

def print_banner(model: str, host: str, yolo: bool):
    lines = [
        "[agent]🤖 ollama-agent[/agent]",
        f"[info]Model : [bold]{model}[/bold][/info]",
        f"[info]Host  : [bold]{host}[/bold][/info]",
    ]
    if yolo:
        lines.append("[yellow]🤠 YOLO mode — commands run without confirmation[/yellow]")
    lines.append("[info]Type [bold]exit[/bold] or [bold]quit[/bold] to stop · [bold]clear[/bold] to reset history[/info]")
    console.print(Panel("\n".join(lines), border_style="cyan"))


def check_ollama(host: str) -> bool:
    try:
        client = ollama.Client(host=host)
        client.list()
        return True
    except Exception:
        return False


def list_available_models(host: str):
    try:
        client = ollama.Client(host=host)
        models = client.list()
        return [m.model for m in models.models]
    except Exception:
        return []


def main():
    parser = argparse.ArgumentParser(
        description="ollama-agent: local CLI coding agent",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--model",  "-m", default="qwen2.5-coder:32b",      help="Ollama model to use (default: qwen2.5-coder:32b)")
    parser.add_argument("--host",         default="http://127.0.0.1:11434", help="Ollama server URL (default: http://127.0.0.1:11434)")
    parser.add_argument("--yolo",  "-y",  action="store_true",               help="YOLO mode: skip confirmation for all shell commands")
    parser.add_argument("--prompt", "-p", default=None,                      help="Run a single prompt and exit (non-interactive)")
    args = parser.parse_args()

    print_banner(args.model, args.host, args.yolo)

    # Check Ollama connection
    if not check_ollama(args.host):
        console.print(f"[error]✗ Cannot reach Ollama at {args.host}[/error]")
        console.print("[info]Make sure Ollama is running:[/info] [bold]ollama serve[/bold]")
        sys.exit(1)

    # Show available models
    models = list_available_models(args.host)
    if models:
        console.print(f"[info]Available models:[/info] {', '.join(models)}")
    console.print()

    history = []

    # Single-prompt mode
    if args.prompt:
        response = run_agent(args.prompt, args.model, history, args.host, args.yolo)
        console.print(Markdown(response))
        return

    # Interactive REPL
    while True:
        try:
            user_input = Prompt.ask("[user]You[/user]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[info]Goodbye![/info]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q"):
            console.print("[info]Goodbye![/info]")
            break

        if user_input.lower() in ("clear", "reset"):
            history.clear()
            console.print("[info]Conversation history cleared.[/info]")
            continue

        if user_input.lower() == "history":
            if not history:
                console.print("[info]No history yet.[/info]")
            else:
                for i, m in enumerate(history):
                    console.print(f"[info][{i}] {m['role']}:[/info] {str(m.get('content', ''))[:80]}")
            continue

        console.print()
        response = run_agent(user_input, args.model, history, args.host, args.yolo)

        history.append({"role": "user",      "content": user_input})
        history.append({"role": "assistant", "content": response})

        console.print()
        console.print(Panel(Markdown(response), title="[agent]🤖 Agent[/agent]", border_style="cyan", expand=False))
        console.print()


if __name__ == "__main__":
    main()
