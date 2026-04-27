# Feishu Claude Code Bot

[English](README.md) | [中文](README.zh-CN.md)

> A Feishu (Lark) bot powered by Claude Code CLI + AxonHub API gateway. Gives your Feishu bot full Claude Code capabilities — file read/write, terminal execution, code search, and more.

## Architecture

```
Feishu User → Feishu Server →(WebSocket)→ Python Bot →(subprocess)→ Claude Code CLI → AxonHub → LLM API
                                      ←──────────────────────────────────────────────────────────────
                                      ← Emoji reactions + Step-by-step messages + Final result
```

## Features

- ✅ Full Claude Code capabilities (file ops, terminal, code search)
- ✅ WebSocket long connection (no public IP/domain needed)
- ✅ Streaming output with real-time thinking process
- ✅ Emoji reaction status indicators (🤔 thinking → ✅ done)
- ✅ Message deduplication
- ✅ Multi-session isolation (independent work directories)
- ✅ Systemd service deployment
- ✅ Zero database dependency

## Quick Start

See [README.zh-CN.md](README.zh-CN.md) for detailed instructions.

```bash
# 1. Deploy AxonHub (OpenAI → Anthropic protocol translation)
# 2. Install Claude Code CLI
# 3. Deploy this bot
# 4. Configure Feishu app permissions
```

## License

MIT
