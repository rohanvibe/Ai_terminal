# AI CMD Assistant

![AI CMD Assistant](https://img.shields.io/badge/AI-SambaNova-cyan)
![Python Version](https://img.shields.io/badge/Python-3.8%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)

A simple, terminal-style desktop AI assistant powered by the **SambaNova API** and `Meta-Llama-3.1-8B-Instruct`. 

Write a prompt in natural English (like *"create a folder named test and open it"*), and the AI will convert it into a Windows CMD command. It asks for your confirmation before safely executing it natively using Python.

---

## ⚡ Features

- **Natural Language to CMD:** Instantly translate English phrases into working Windows commands.
- **Safety Checker:** Automatically blocks destructive commands (like `format`, `shutdown`, `rmdir /s C:\`, etc.).
- **Execution Confirmation:** Always prompts `Run this command? [y/n/e]` before executing anything.
- **Explain Mode (`e`):** Confused by a generated command? Ask the AI to explain what it does in plain English before running it.
- **History Tracker:** Saves your executed and blocked command history. Type `history` at any time to review.
- **Beautiful UI:** Custom ANSI colored terminal interface.

---

## 🛠️ Setup & Installation

Follow these steps to get the assistant running on your Windows machine.

### 1. Requirements

- **Python 3.8+** must be installed on your system. 
  - Ensure you check "Add Python to PATH" during installation.
- A **SambaNova Cloud API Key**. 
  - Get one for free at [cloud.sambanova.ai](https://cloud.sambanova.ai).

### 2. Clone the Repository

Open your Command Prompt or PowerShell and run:
```cmd
git clone https://github.com/yourusername/ai-terminal-assistant.git
cd ai-terminal-assistant
```

### 3. Install Dependencies

Install the required Python libraries (`requests` and `python-dotenv`):
```cmd
pip install -r requirements.txt
```

### 4. Configure Your API Key

1. Find the file named `.env.example` in the project folder.
2. Rename it to exactly `.env`.
3. Open `.env` in any text editor (like Notepad) and paste your SambaNova API key:

```env
SAMBANOVA_API_KEY=your_actual_api_key_goes_here
```

---

## 🚀 How to Use

Run the script from your terminal:

```cmd
python ai_terminal.py
```

### Example Usage

You will be greeted by the AI prompt `⟩`. Just type what you want to do:

1. **User input:** 
   `⟩ make a new file called notes.txt and write hello world inside it`
2. **AI Generates:** 
   `echo hello world > notes.txt`
3. **Confirmation:** 
   `Run this command? [y] yes  [n] cancel  [e] explain →` 
4. **Action:** 
   Type `y` and hit Enter. The assistant executes the command and shows you the result!

### Built-in Commands

Instead of natural language, you can also type these built-in keywords:
- `history` - View your recent commands
- `help` - Show the help menu
- `clear` - Clear the terminal screen
- `exit` or `quit` - Close the assistant

---

## 🛡️ Safety Notice

While this script implements a **keyword-based safety filter** to block obviously dangerous commands, AI can occasionally generate unexpected or indirect commands. 

**ALWAYS read and understand the command generated before pressing `y`!** If you are unsure what a command does, press `e` to ask the AI for an explanation, or press `n` to cancel.

---

## 🤝 Contributing

Contributions are welcome! If you want to expand the safety filters, add support for PowerShell/Linux, or improve the UI:
1. Fork the repo.
2. Create your feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.
