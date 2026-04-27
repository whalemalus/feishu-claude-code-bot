# 🤖 Feishu Claude Code Bot

> **Claude Code in Feishu — your AI coding assistant, now available everywhere.**

[English](README.en.md) | [中文](README.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-green.svg)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)
[![Feishu](https://img.shields.io/badge/Feishu-Bot-00D6B9.svg)](https://open.feishu.cn/)

---

## 🎬 What is this?

A **minimalist Feishu bot** that gives you **full Claude Code capabilities** right inside Feishu on your phone or computer.

```
You send a message in Feishu → Bot receives → Claude Code executes → Result sent back to Feishu
```

**No public IP, no domain, no reverse proxy.** WebSocket long connection, works out of the box.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🧠 **Full Claude Code** | File read/write, terminal execution, code search, project analysis |
| 📡 **Real-time Feedback** | Streaming output, real-time thinking process and tool calls |
| 😊 **Emoji Status** | 🤔 Thinking → ✅ Done, at a glance |
| 🔒 **Session Isolation** | Each chat gets its own working directory |
| 🚀 **Zero-dependency Deploy** | One Python file + Systemd, done in 5 minutes |
| 🔌 **Protocol Translation** | AxonHub gateway, supports any OpenAI-compatible API |

---

## 🏗️ Architecture

```
┌─────────────┐     WebSocket      ┌─────────────┐     CLI      ┌─────────────┐
│  Feishu User │ ←───────────────→ │  Python Bot  │ ──────────→ │ Claude Code │
│  (Mobile/PC) │    Real-time      │  (Local)     │             │    CLI      │
└─────────────┘    Bidirectional    └─────────────┘             └──────┬──────┘
                                                                       │
                                                               Anthropic API
                                                                       │
                                                                ┌──────▼──────┐
                                                                │   AxonHub   │
                                                                │  Protocol   │
                                                                │  Gateway    │
                                                                └──────┬──────┘
                                                                       │
                                                               OpenAI-Compatible
                                                                       │
                                                                ┌──────▼──────┐
                                                                │  Any LLM    │
                                                                │ mimo/deepseek│
                                                                │  /qwen...   │
                                                                └─────────────┘
```

---

## 🚀 Quick Start

### 1. Prerequisites

- A server with Docker installed
- Feishu enterprise custom app ([Create Guide](https://open.feishu.cn/app))
- Any OpenAI-compatible LLM API

### 2. One-click Deploy

```bash
git clone https://github.com/whalemalus/feishu-claude-code-bot.git
cd feishu-claude-code-bot
chmod +x setup.sh
./setup.sh
```

### 3. Configure Environment Variables

```bash
# Edit config
nano /opt/feishu-claude-bot/.env

# Fill in your credentials
FEISHU_APP_ID=cli_xxxxxxxxxx
FEISHU_APP_SECRET=***
LLM_API_KEY=***
LLM_BASE_URL=https://api.openai.com/v1
```

### 4. Start the Service

```bash
systemctl start feishu-claude-bot
systemctl status feishu-claude-bot
```

**🎉 Done!** Search for your bot name in Feishu and start chatting.

---

## 💡 Usage Examples

```
You: Write a Python quicksort
Bot: 🤔 Thinking...
Bot: 📝 Step 1: Writing quicksort.py
Bot: ✅ Done → 📝 quicksort.py

def quicksort(arr):
    if len(arr) <= 1:
        return arr
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return quicksort(left) + middle + quicksort(right)

print(quicksort([3,6,8,10,1,2,1]))
```

---

## 🔧 Why This Design?

### Why Claude Code CLI instead of direct API calls?

| Approach | Capabilities |
|----------|-------------|
| Direct API | ❌ Chat only |
| Claude Code CLI | ✅ File read/write, terminal execution, code search, tool chains |

The CLI version is a **real coding assistant**. The API is just a chatbot.

### Why AxonHub?

Claude Code only recognizes Anthropic's official model names. If you're using third-party APIs like mimo, deepseek, or qwen, you need AxonHub for **protocol translation + model name mapping**.

```
Claude Code → claude-sonnet-4-6
         ↓ (AxonHub translates)
Third-party API → mimo-v2.5-pro
```

### Why claude-user?

Claude Code refuses to run as root (security). Creating a regular user `claude-user` to execute it provides both security and isolation.

---

## 📁 File Structure

```
/opt/feishu-claude-bot/
├── bot.py              # Bot main program (~200 lines, no deps)
├── .env                # Environment variables (not in Git)
├── setup.sh            # One-click deploy script
└── README.md           # This file

/etc/systemd/system/
└── feishu-claude-bot.service  # Systemd service

/home/claude-user/
└── Claude Projects/    # Claude Code working directory
    └── chat_xxxxxxxx/  # Per-session isolated directory
```

---

## 📋 Bot Commands

| Command | Description |
|---------|-------------|
| Send any message | Triggers Claude Code |
| `/clear` or `清除对话` | Clear current session context |
| `/help` or `帮助` | Show usage help |

---

## 🔍 Status Indicators

| Emoji | Meaning |
|-------|---------|
| 🤔 | Thinking / Processing |
| ✅ | Done |
| ⏰ | Timeout |
| ❌ | Error |

---

## 🛠️ Common Commands

```bash
# Check status
systemctl status feishu-claude-bot

# View live logs
journalctl -u feishu-claude-bot -f

# Restart service
systemctl restart feishu-claude-bot

# View error logs
journalctl -u feishu-claude-bot -p err --since "1 hour ago"
```

---

## ❓ FAQ

### Q: Bot doesn't reply?

1. Check permissions: `im:message`, `im:message:send_as_bot`, `im:message.p2p_msg:readonly`
2. Check event subscription: `im.message.receive_v1`
3. Check if the app is published

### Q: "Invalid API Key" error?

Make sure `LLM_API_KEY` in `.env` is the AxonHub-generated Key (prefix `ah-`), not the upstream API Key.

### Q: "model not found" error?

Check that model mapping is correctly configured in AxonHub.

### Q: Responses are too slow?

Claude Code needs time for complex tasks. You can:
- Simplify your task description
- Reduce `MAX_TURNS` parameter
- Use a faster model

---

## 🤝 Contributing

Issues and Pull Requests are welcome!

1. Fork this repo
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'Add amazing feature'`
4. Push the branch: `git push origin feature/amazing-feature`
5. Submit a Pull Request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [Anthropic](https://www.anthropic.com/) - Claude Code
- [AxonHub](https://github.com/looplj/axonhub) - API Protocol Translation Gateway
- [Feishu Open Platform](https://open.feishu.cn/) - Bot API

---

<div align="center">

**If this project helps you, give it a ⭐ Star!**

[![Star History Chart](https://api.star-history.com/svg?repos=whalemalus/feishu-claude-code-bot&type=Date)](https://star-history.com/#whalemalus/feishu-claude-code-bot&Date)

</div>
