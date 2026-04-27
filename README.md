# 🤖 Feishu Claude Code Bot

> **把 Claude Code 塞进飞书 —— 你的 AI 编程助手，现在随时随地可用。**

[English](README.en.md) | [中文](README.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-green.svg)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)
[![Feishu](https://img.shields.io/badge/Feishu-Bot-00D6B9.svg)](https://open.feishu.cn/)

---

## 🎬 这是什么？

一个 **极简的飞书机器人**，让你在手机/电脑的飞书里直接使用 **完整的 Claude Code 能力**。

```
你在飞书发消息 → Bot 接收 → Claude Code 执行 → 结果回传飞书
```

**不需要公网 IP，不需要域名，不需要反向代理。** WebSocket 长连接，开箱即用。

---

## ✨ 特性

| 特性 | 说明 |
|------|------|
| 🧠 **完整 Claude Code** | 文件读写、终端执行、代码搜索、项目分析 |
| 📡 **实时反馈** | 流式输出，实时显示思考过程和工具调用 |
| 😊 **表情状态** | 🤔思考中 → ✅完成，一目了然 |
| 🔒 **会话隔离** | 每个聊天独立工作目录，互不干扰 |
| 🚀 **零依赖部署** | 一个 Python 文件 + Systemd，5 分钟搞定 |
| 🔌 **协议翻译** | AxonHub 网关，支持任意 OpenAI 兼容 API |

---

## 🏗️ 架构

```
┌─────────────┐     WebSocket      ┌─────────────┐     CLI      ┌─────────────┐
│   飞书用户   │ ←───────────────→ │  Python Bot  │ ──────────→ │ Claude Code │
│  (手机/PC)   │    实时双向通信     │  (本机运行)   │             │    CLI      │
└─────────────┘                    └─────────────┘             └──────┬──────┘
                                                                      │
                                                              Anthropic API
                                                                      │
                                                               ┌──────▼──────┐
                                                               │   AxonHub   │
                                                               │  协议翻译网关 │
                                                               └──────┬──────┘
                                                                      │
                                                              OpenAI 兼容 API
                                                                      │
                                                               ┌──────▼──────┐
                                                               │  任意 LLM   │
                                                               │ mimo/deepseek│
                                                               │   /qwen...  │
                                                               └─────────────┘
```

---

## 🚀 快速开始

### 1. 前置条件

- 一台服务器（已安装 Docker）
- 飞书企业自建应用（[创建指南](https://open.feishu.cn/app)）
- 任意 OpenAI 兼容的 LLM API

### 2. 一键部署

```bash
git clone https://github.com/whalemalus/feishu-claude-code-bot.git
cd feishu-claude-code-bot
chmod +x setup.sh
./setup.sh
```

### 3. 配置环境变量

```bash
# 编辑配置
nano /opt/feishu-claude-bot/.env

# 填入你的凭证
FEISHU_APP_ID=cli_xxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxx
LLM_API_KEY=sk-xxxxxxxxxxxxxxxx
LLM_BASE_URL=https://api.openai.com/v1
```

### 4. 启动服务

```bash
systemctl start feishu-claude-bot
systemctl status feishu-claude-bot
```

**🎉 完成！** 在飞书中搜索你的机器人名称，开始对话。

---

## 💡 使用示例

```
你: 帮我写一个 Python 快速排序
Bot: 🤔 思考中...
Bot: 📝 步骤1: 写入 quicksort.py
Bot: ✅ 完成 → 📝 quicksort.py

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

## 🔧 为什么这样设计？

### 为什么用 Claude Code CLI 而不是直接调 API？

| 方案 | 能力 |
|------|------|
| 直接调 API | ❌ 只能聊天 |
| Claude Code CLI | ✅ 文件读写、终端执行、代码搜索、工具链 |

CLI 版本才是**真正的编程助手**，API 只是聊天机器人。

### 为什么用 AxonHub？

Claude Code 只认 Anthropic 官方模型名称。如果你用的是 mimo、deepseek、qwen 等第三方 API，需要 AxonHub 做**协议翻译 + 模型名映射**。

```
Claude Code → claude-sonnet-4-6
         ↓ (AxonHub 翻译)
第三方 API → mimo-v2.5-pro
```

### 为什么需要 claude-user？

Claude Code 禁止以 root 运行（安全考虑）。创建普通用户 `claude-user` 来执行，既安全又隔离。

---

## 📁 文件结构

```
/opt/feishu-claude-bot/
├── bot.py              # Bot 主程序（~200行，无依赖）
├── .env                # 环境变量（不提交到 Git）
├── setup.sh            # 一键部署脚本
└── README.md           # 本文件

/etc/systemd/system/
└── feishu-claude-bot.service  # Systemd 服务

/home/claude-user/
└── Claude Projects/    # Claude Code 工作目录
    └── chat_xxxxxxxx/  # 每个会话独立目录
```

---

## 📋 Bot 命令

| 命令 | 说明 |
|------|------|
| 直接发消息 | 触发 Claude Code 处理 |
| `/clear` 或 `清除对话` | 清除当前会话上下文 |
| `/help` 或 `帮助` | 查看使用说明 |

---

## 🔍 状态指示

| 表情 | 含义 |
|------|------|
| 🤔 | 正在思考/处理中 |
| ✅ | 处理完成 |
| ⏰ | 处理超时 |
| ❌ | 处理出错 |

---

## 🛠️ 常用命令

```bash
# 查看状态
systemctl status feishu-claude-bot

# 查看实时日志
journalctl -u feishu-claude-bot -f

# 重启服务
systemctl restart feishu-claude-bot

# 查看错误日志
journalctl -u feishu-claude-bot -p err --since "1 hour ago"
```

---

## ❓ 常见问题

### Q: 飞书机器人不回复？

1. 检查权限：`im:message`、`im:message:send_as_bot`、`im:message.p2p_msg:readonly`
2. 检查事件订阅：`im.message.receive_v1`
3. 检查应用是否已发布

### Q: 报错 "Invalid API Key"？

确认 `.env` 中的 `LLM_API_KEY` 是 AxonHub 生成的 Key（前缀 `ah-`），不是上游 API Key。

### Q: 报错 "model not found"？

检查 AxonHub 中的模型映射是否正确配置。

### Q: 回复太慢？

Claude Code 处理复杂任务需要时间。可以：
- 简化任务描述
- 减少 `MAX_TURNS` 参数
- 使用更快的模型

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/amazing-feature`
3. 提交更改：`git commit -m 'Add amazing feature'`
4. 推送分支：`git push origin feature/amazing-feature`
5. 提交 Pull Request

---

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- [Anthropic](https://www.anthropic.com/) - Claude Code
- [AxonHub](https://github.com/looplj/axonhub) - API 协议翻译网关
- [飞书开放平台](https://open.feishu.cn/) - Bot API

---

<div align="center">

**如果这个项目对你有帮助，请给个 ⭐ Star 支持一下！**

[![Star History Chart](https://api.star-history.com/svg?repos=whalemalus/feishu-claude-code-bot&type=Date)](https://star-history.com/#whalemalus/feishu-claude-code-bot&Date)

</div>
