"""
AI CMD Assistant — Powered by SambaNova API
Converts natural language into Windows CMD commands with safety checks.
"""

import os
import sys
import requests
import subprocess
import json
from datetime import datetime
from dotenv import load_dotenv

# ─────────────────────────────────────────────
#  Load environment variables
# ─────────────────────────────────────────────
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(env_path)
API_KEY = os.getenv("SAMBANOVA_API_KEY", "")

# ─────────────────────────────────────────────
#  ANSI Color Palette
# ─────────────────────────────────────────────
class Color:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    GREEN   = "\033[92m"
    CYAN    = "\033[96m"
    YELLOW  = "\033[93m"
    RED     = "\033[91m"
    MAGENTA = "\033[95m"
    BLUE    = "\033[94m"
    WHITE   = "\033[97m"
    GREY    = "\033[90m"

# ─────────────────────────────────────────────
#  Constants
# ─────────────────────────────────────────────
API_URL   = "https://api.sambanova.ai/v1/chat/completions"
MODEL     = "Meta-Llama-3.1-8B-Instruct"
HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "command_history.json")

SYSTEM_PROMPT = (
    "You are a system that converts natural language into Windows CMD commands. "
    "Output ONLY the raw command with no explanation, no markdown, no code fences, "
    "no additional text. Just the command itself."
)

EXPLAIN_PROMPT = (
    "You are a helpful assistant. The user ran the following Windows CMD command: '{cmd}'. "
    "Explain in 2-3 short sentences what this command does in plain English."
)

# ─────────────────────────────────────────────
#  Dangerous patterns (safety filter)
# ─────────────────────────────────────────────
BLOCKED_PATTERNS = [
    "format",
    "shutdown",
    "diskpart",
    r"del\s+[a-zA-Z]:\\",
    r"rd\s+/s\s+[a-zA-Z]:\\",
    r"rmdir\s+/s\s+[a-zA-Z]:\\",
    "del /f /s /q c:\\",
    "rm -rf /",
    "cipher /w:c",
    "sfc /scannow",            # requires elevation — block for safety
    "bcdedit",
    "bootrec",
    "wbadmin delete",
    "reg delete hklm",
    "reg delete hkcu\\software\\microsoft\\windows",
    "taskkill /f /im svchost",
]

# ─────────────────────────────────────────────
#  Command History
# ─────────────────────────────────────────────
def load_history() -> list:
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(entry: dict):
    history = load_history()
    history.append(entry)
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)

def show_history():
    history = load_history()
    if not history:
        print(f"\n{Color.YELLOW}  No command history yet.{Color.RESET}\n")
        return
    print(f"\n{Color.CYAN}{Color.BOLD}  ── Command History ──────────────────────────{Color.RESET}")
    for i, entry in enumerate(history[-15:], 1):          # show last 15
        ts   = entry.get("timestamp", "?")
        cmd  = entry.get("command", "?")
        ran  = entry.get("executed", False)
        mark = f"{Color.GREEN}✔" if ran else f"{Color.RED}✘"
        print(f"  {Color.GREY}{i:>2}. {Color.DIM}{ts}{Color.RESET}  {mark}{Color.RESET}  {Color.WHITE}{cmd}{Color.RESET}")
    print(f"{Color.CYAN}  ──────────────────────────────────────────────{Color.RESET}\n")

# ─────────────────────────────────────────────
#  API Calls
# ─────────────────────────────────────────────
def get_command(prompt: str) -> str:
    """Send natural language to SambaNova and get a CMD command back."""
    if not API_KEY:
        raise ValueError(
            "SAMBANOVA_API_KEY is not set. Please add it to your .env file."
        )

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": prompt},
        ],
        "temperature": 0.1,
        "max_tokens": 256,
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data    = response.json()
        command = data["choices"][0]["message"]["content"].strip()
        # Strip markdown fences if the model added them anyway
        if command.startswith("```"):
            lines   = command.splitlines()
            command = "\n".join(
                line for line in lines if not line.startswith("```")
            ).strip()
        return command
    except requests.exceptions.ConnectionError:
        raise ConnectionError("Cannot reach SambaNova API. Check your internet connection.")
    except requests.exceptions.Timeout:
        raise TimeoutError("API request timed out. Please try again.")
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"API HTTP error: {e.response.status_code} — {e.response.text}")
    except (KeyError, IndexError):
        raise RuntimeError("Unexpected API response format.")

def get_explanation(command: str) -> str:
    """Ask the AI to explain what a command does."""
    if not API_KEY:
        return "API key not set — cannot fetch explanation."

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": EXPLAIN_PROMPT.format(cmd=command),
            }
        ],
        "temperature": 0.3,
        "max_tokens": 150,
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"Could not fetch explanation: {e}"

# ─────────────────────────────────────────────
#  Safety Filter
# ─────────────────────────────────────────────
def is_safe(command: str) -> bool:
    """Return True if the command is safe to run."""
    import re
    lower = command.lower().strip()
    for pattern in BLOCKED_PATTERNS:
        # Test as both literal substring and regex
        try:
            if re.search(pattern, lower, re.IGNORECASE):
                return False
        except re.error:
            if pattern.lower() in lower:
                return False
    return True

# ─────────────────────────────────────────────
#  Command Execution
# ─────────────────────────────────────────────
def run_command(command: str) -> dict:
    """Execute a CMD command and return stdout/stderr/returncode."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {
            "stdout":      result.stdout.strip(),
            "stderr":      result.stderr.strip(),
            "returncode":  result.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"stdout": "", "stderr": "Command timed out (60 s).", "returncode": -1}
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "returncode": -1}

# ─────────────────────────────────────────────
#  UI Helpers
# ─────────────────────────────────────────────
def print_banner():
    os.system("cls" if os.name == "nt" else "clear")
    banner = f"""
{Color.CYAN}{Color.BOLD}
  ╔══════════════════════════════════════════════════╗
  ║          AI CMD ASSISTANT  ·  SambaNova          ║
  ║     Natural Language  →  Windows CMD Commands    ║
  ╚══════════════════════════════════════════════════╝
{Color.RESET}
  {Color.GREY}Model : {Color.WHITE}{MODEL}
  {Color.GREY}Type  : {Color.WHITE}your request in plain English
  {Color.GREY}Help  : {Color.WHITE}type  help  |  history  |  exit{Color.RESET}
"""
    print(banner)

def print_divider():
    print(f"\n{Color.GREY}  {'─' * 50}{Color.RESET}")

def print_help():
    print(f"""
{Color.CYAN}{Color.BOLD}  ── Help ────────────────────────────────────────────{Color.RESET}
  {Color.WHITE}Any text{Color.RESET}     →  Converts your prompt to a CMD command
  {Color.WHITE}history {Color.RESET}     →  Shows last 15 executed commands
  {Color.WHITE}clear   {Color.RESET}     →  Clears the screen
  {Color.WHITE}help    {Color.RESET}     →  Shows this help message
  {Color.WHITE}exit / quit{Color.RESET}  →  Exits the program

  {Color.CYAN}During command confirmation:{Color.RESET}
  {Color.WHITE}y{Color.RESET}  →  Run the command
  {Color.WHITE}n{Color.RESET}  →  Cancel
  {Color.WHITE}e{Color.RESET}  →  Explain what the command does first
  {Color.CYAN}  ────────────────────────────────────────────────────{Color.RESET}
""")

def print_result(result: dict):
    print_divider()
    rc = result["returncode"]
    if rc == 0:
        print(f"\n  {Color.GREEN}{Color.BOLD}✔  Command completed successfully{Color.RESET}")
    else:
        print(f"\n  {Color.RED}{Color.BOLD}✘  Command exited with code {rc}{Color.RESET}")

    if result["stdout"]:
        print(f"\n{Color.WHITE}  Output:{Color.RESET}")
        for line in result["stdout"].splitlines():
            print(f"  {Color.GREY}│{Color.RESET} {line}")

    if result["stderr"]:
        print(f"\n{Color.RED}  Error:{Color.RESET}")
        for line in result["stderr"].splitlines():
            print(f"  {Color.RED}│{Color.RESET} {line}")
    print()

# ─────────────────────────────────────────────
#  Request Processing
# ─────────────────────────────────────────────
def process_request(user_input: str, is_oneshot: bool = False):
    # ── Built-in commands ─────────────────
    if not user_input:
        return
    if user_input.lower() in ("exit", "quit", "q"):
        if not is_oneshot:
            print(f"\n{Color.YELLOW}  Goodbye!{Color.RESET}\n")
        sys.exit(0)
    if user_input.lower() == "help":
        print_help()
        return
    if user_input.lower() == "history":
        show_history()
        return
    if user_input.lower() == "clear":
        print_banner()
        return

    # ── AI translation ────────────────────
    print(f"\n  {Color.CYAN}⟳  Thinking…{Color.RESET}", end="", flush=True)
    try:
        command = get_command(user_input)
    except (ValueError, ConnectionError, TimeoutError, RuntimeError) as e:
        print(f"\r  {Color.RED}✘  Error: {e}{Color.RESET}\n")
        return

    print(f"\r{' ' * 20}\r", end="")       # clear "Thinking…"

    print_divider()
    print(f"\n  {Color.YELLOW}{Color.BOLD}Generated Command:{Color.RESET}")
    print(f"\n    {Color.WHITE}{Color.BOLD}{command}{Color.RESET}\n")

    # ── Safety check ──────────────────────
    if not is_safe(command):
        print(
            f"  {Color.RED}{Color.BOLD}🛡  Command blocked for safety."
            f"{Color.RESET}"
            f"\n  {Color.GREY}This command matches a dangerous pattern "
            f"and will not be executed.{Color.RESET}\n"
        )
        save_history({
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "prompt":    user_input,
            "command":   command,
            "executed":  False,
            "blocked":   True,
        })
        return

    # ── Confirmation ──────────────────────
    print(
        f"  {Color.CYAN}Run this command? "
        f"{Color.WHITE}[y]{Color.RESET} yes  "
        f"{Color.WHITE}[n]{Color.RESET} cancel  "
        f"{Color.WHITE}[e]{Color.RESET} explain"
    )

    while True:
        try:
            choice = input(
                f"  {Color.CYAN}→ {Color.RESET}"
            ).strip().lower()
        except (KeyboardInterrupt, EOFError):
            choice = "n"

        if choice in ("y", "yes"):
            print(f"\n  {Color.GREEN}▶  Executing…{Color.RESET}\n")
            result = run_command(command)
            print_result(result)
            save_history({
                "timestamp":  datetime.now().isoformat(timespec="seconds"),
                "prompt":     user_input,
                "command":    command,
                "executed":   True,
                "returncode": result["returncode"],
            })
            break

        elif choice in ("n", "no", ""):
            print(f"\n  {Color.YELLOW}  Cancelled.{Color.RESET}\n")
            save_history({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "prompt":    user_input,
                "command":   command,
                "executed":  False,
            })
            break

        elif choice in ("e", "explain"):
            print(f"\n  {Color.CYAN}⟳  Fetching explanation…{Color.RESET}", end="", flush=True)
            explanation = get_explanation(command)
            print(f"\r{' ' * 35}\r", end="")
            print(f"\n  {Color.MAGENTA}{Color.BOLD}Explanation:{Color.RESET}")
            print(f"  {Color.WHITE}{explanation}{Color.RESET}\n")
            print(
                f"  {Color.CYAN}Run this command? "
                f"{Color.WHITE}[y]{Color.RESET} yes  "
                f"{Color.WHITE}[n]{Color.RESET} cancel"
            )

        else:
            print(f"  {Color.YELLOW}  Please enter y, n, or e.{Color.RESET}")

# ─────────────────────────────────────────────
#  Main Loop
# ─────────────────────────────────────────────
def main():
    # Enable ANSI on Windows
    if os.name == "nt":
        os.system("color")

    # One-shot command from sys.argv
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
        process_request(prompt, is_oneshot=True)
        sys.exit(0)

    print_banner()

    while True:
        try:
            user_input = input(
                f"\n{Color.MAGENTA}{Color.BOLD}  ⟩ {Color.RESET}"
            ).strip()
            process_request(user_input)
        except (KeyboardInterrupt, EOFError):
            print(f"\n\n{Color.YELLOW}  Goodbye!{Color.RESET}\n")
            sys.exit(0)

if __name__ == "__main__":
    main()
