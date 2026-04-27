# 飞书 Claude Code Bot

> 通过 AxonHub API 网关 + Claude Code CLI，让飞书机器人拥有完整的 Claude Code 能力（文件读写、终端执行、代码搜索等）。

## 架构

```
飞书用户
  │
  │ 发送消息
  ▼
飞书服务器 ──(WebSocket)──→ Python Bot ──(subprocess)──→ Claude Code CLI
  ▲                          │                              │
  │                          │                              ▼
  │                    飞书 API                    AxonHub API Gateway
  │                          │                              │
  │                          ▼                              ▼
  └─── 回复消息 ◀──── 飞书机器人 ◀──── 解析输出 ◀──── Anthropic API
```

**核心流程：**
```
飞书消息 → Python Bot → subprocess 调用 claude -p → 流式解析 → 飞书回复
```

## 特性

- ✅ 完整 Claude Code 能力（文件读写、终端执行、代码搜索）
- ✅ WebSocket 长连接（无需公网 IP/域名）
- ✅ 流式输出，实时显示思考过程和工具调用
- ✅ 消息表情回复显示状态（🤔思考中 → ✅完成）
- ✅ 消息去重（防止重复处理）
- ✅ 多会话隔离（每个聊天独立工作目录）
- ✅ Systemd 服务化部署
- ✅ 零数据库依赖

## 前置条件

| 组件 | 说明 |
|------|------|
| Docker | 运行 AxonHub |
| Python 3.10+ | 运行 Bot |
| 飞书自建应用 | App ID + App Secret |
| 上游 LLM API | OpenAI 兼容格式（如 mimo、deepseek 等） |

## 快速开始

### 1. 部署 AxonHub API 网关

AxonHub 将任意 OpenAI 兼容 API 转换为 Anthropic 格式，供 Claude Code 使用。

```bash
mkdir -p /opt/axonhub/data
cd /opt/axonhub

cat > docker-compose.yml << 'EOF'
services:
  axonhub:
    image: looplj/axonhub:latest
    container_name: axonhub-app
    ports:
      - "8090:8090"
    volumes:
      - ./data:/app/data
    environment:
      - AXONHUB_DB_DIALECT=sqlite3
      - AXONHUB_DB_DSN=file:/app/data/axonhub.db?cache=shared&_fk=1&_pragma=journal_mode(WAL)
    restart: unless-stopped
EOF

docker compose up -d
```

初始化并配置（详见 [axonhub-api-gateway skill](#axonhub-配置)）：

```bash
# 初始化系统
curl -s -X POST http://localhost:8090/admin/system/initialize \
  -H "Content-Type: application/json" \
  -d '{"ownerEmail":"admin@axonhub.local","ownerPassword":"<密码>","ownerFirstName":"Admin","ownerLastName":"User","brandName":"AxonHub Gateway"}'

# 登录获取 JWT
TOKEN=$(curl -s -X POST http://localhost:8090/admin/auth/signin \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@axonhub.local","password":"<密码>"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")

# 创建 Channel（上游 API）
curl -s -X POST http://localhost:8090/admin/graphql \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { createChannel(input: { type: openai, name: \"LLM API\", baseURL: \"<上游API地址>\", credentials: { apiKey: \"<上游API Key>\" }, supportedModels: [\"<模型名>\"], defaultTestModel: \"<模型名>\" }) { id name status } }"}'

# 启用 Channel
curl -s -X POST http://localhost:8090/admin/graphql \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { updateChannelStatus(id: \"gid://axonhub/Channel/1\", status: enabled) { id name status } }"}'

# 设置模型映射（将 Claude 模型名映射到你的模型）
curl -s -X POST http://localhost:8090/admin/graphql \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { updateChannel(id: \"gid://axonhub/Channel/1\", input: { settings: { modelMappings: [{ from: \"claude-haiku-4-5-20251001\", to: \"<模型名>\" }, { from: \"claude-sonnet-4-6\", to: \"<模型名>\" }] } }) { id settings { modelMappings { from to } } } }"}'

# 创建 API Key（供 Claude Code 使用）
curl -s -X POST http://localhost:8090/admin/graphql \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { createAPIKey(input: { name: \"Claude Code Key\", projectID: \"gid://axonhub/Project/1\" }) { id key name } }"}'
```

### 2. 安装 Claude Code CLI

```bash
# 安装 Node.js（如未安装）
curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
apt-get install -y nodejs

# 安装 Claude Code
npm install -g @anthropic-ai/claude-code

# 创建普通用户（root 不能运行 Claude Code）
useradd -m -s /bin/bash claude-user
```

### 3. 部署飞书机器人

```bash
# 安装依赖
pip3 install lark-oapi requests

# 创建 Bot 目录
mkdir -p /opt/feishu-claude-bot

# 下载 bot.py（或手动创建）
# 将 bot.py 放到 /opt/feishu-claude-bot/bot.py

# 创建 systemd 服务
cat > /etc/systemd/system/feishu-claude-bot.service << 'EOF'
[Unit]
Description=Feishu Claude Code Bot
After=network.target docker.service

[Service]
Type=simple
User=root
WorkingDirectory=/opt/feishu-claude-bot
ExecStart=/usr/bin/python3 /opt/feishu-claude-bot/bot.py
Restart=always
RestartSec=10
Environment=FEISHU_APP_ID=<你的App ID>
Environment=FEISHU_APP_SECRET=<你的App Secret>
Environment=AXONHUB_API_KEY=<AxonHub生成的API Key>
Environment=AXONHUB_BASE_URL=http://localhost:8090/anthropic
Environment=CLAUDE_USER=claude-user
Environment=CLAUDE_WORK_DIR=/home/claude-user/Claude Projects

[Install]
WantedBy=multi-user.target
EOF

# 启动
systemctl daemon-reload
systemctl enable feishu-claude-bot
systemctl start feishu-claude-bot
```

### 4. 飞书应用配置

在 [飞书开发者后台](https://open.feishu.cn/app) 完成以下配置：

1. **开启机器人能力**：应用功能 → 机器人 → 启用
2. **添加权限**：
   - `im:message` — 获取与发送消息
   - `im:message:send_as_bot` — 以机器人身份发送
   - `im:message.p2p_msg:readonly` — 读取私聊消息
   - `im:message:reactions` — 添加/删除表情回复
3. **订阅事件**：事件与回调 → 添加 `im.message.receive_v1`
4. **发布应用**：版本管理与发布 → 创建版本 → 提交审核

## Bot 功能

### 命令

| 命令 | 功能 |
|------|------|
| 直接发消息 | 调用 Claude Code 处理 |
| `清除对话` / `/clear` | 清除工作目录和上下文 |
| `帮助` / `/help` | 查看使用说明 |

### 状态指示

| 表情 | 含义 |
|------|------|
| 🤔 THINKING | 正在处理 |
| ✅ DONE | 处理完成 |
| ⏰ TIMEOUT | 执行超时 |

### 流式输出

Bot 会实时发送 Claude Code 的执行步骤：
- 💭 思考过程
- ⚙️ 执行命令
- 📝 写入文件
- 📖 读取文件
- 🔧 其他工具调用

## 技术细节

### 为什么用 Claude Code CLI 而不是直接调用 API？

| 方案 | 优点 | 缺点 |
|------|------|------|
| 直接调用 Anthropic API | 简单、快速 | 只能聊天，无工具能力 |
| Claude Code CLI | 完整工具能力（文件、终端、搜索） | 需要 subprocess 调用 |

### 为什么用 AxonHub？

Claude Code 只支持 Anthropic 官方模型名。如果你使用第三方 API（如 mimo、deepseek），需要 AxonHub 做协议转换：

```
Claude Code ──(Anthropic格式)──→ AxonHub ──(OpenAI格式)──→ 第三方API
```

### 为什么需要 claude-user？

Claude Code 禁止以 root 身份运行 `--dangerously-skip-permissions`，因为 root 权限太高，一条错误命令就可能毁掉系统。

### 消息去重

飞书可能重复推送同一条消息。Bot 使用内存缓存（60 秒窗口）进行去重：

```python
processed_messages = {}
if message_id in processed_messages:
    return  # 跳过重复
processed_messages[message_id] = time.time()
```

### 多会话隔离

每个飞书聊天有独立的工作目录：

```
/home/claude-user/Claude Projects/
├── chat_a1b2c3d4/    # 会话 A
├── chat_e5f6g7h8/    # 会话 B
└── ...
```

## 文件结构

```
/opt/feishu-claude-bot/
├── bot.py                    # Bot 主程序
└── (无其他文件，零依赖数据库)

/opt/axonhub/
├── docker-compose.yml        # AxonHub Docker 配置
└── data/
    └── axonhub.db            # SQLite 数据库

/etc/systemd/system/
└── feishu-claude-bot.service # Systemd 服务文件

/home/claude-user/
├── .claude/
│   └── settings.json         # Claude Code 配置
└── Claude Projects/          # 工作目录
```

## 常用命令

```bash
# 查看 Bot 状态
systemctl status feishu-claude-bot

# 查看实时日志
journalctl -u feishu-claude-bot -f

# 重启 Bot
systemctl restart feishu-claude-bot

# 查看 AxonHub 状态
curl http://localhost:8090/health

# 重启 AxonHub
cd /opt/axonhub && docker compose restart
```

## 常见问题

### 机器人不回复

1. 检查 Bot 服务：`systemctl status feishu-claude-bot`
2. 检查日志：`journalctl -u feishu-claude-bot -n 20`
3. 检查 AxonHub：`curl http://localhost:8090/health`
4. 检查飞书权限和事件订阅

### Claude Code 报错 "cannot be used with root/sudo"

Bot 使用 `sudo -u claude-user` 执行 Claude Code。如果仍有问题：
```bash
# 检查 claude-user 是否存在
id claude-user

# 手动测试
sudo -u claude-user bash -c 'echo "test" | claude -p "say OK"'
```

### 模型找不到 (model not found)

检查 AxonHub 的模型映射：
```bash
# 查询 Channel 状态和模型映射
curl -s -X POST http://localhost:8090/admin/graphql \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{"query":"query { queryChannels(input:{first:10}) { edges { node { id name status settings { modelMappings { from to } } } } } }"}'
```

### 表情回复失败

检查飞书应用是否开通了 `im:message:reactions` 权限。

## 安全注意事项

- `--dangerously-skip-permissions` 会让 Claude Code 自动执行所有操作（读写文件、执行命令）
- 建议限制工作目录权限
- 生产环境建议使用独立的低权限用户
- 不要在工作目录中存放敏感信息

## 致谢

- [AxonHub](https://github.com/looplj/axonhub) — API 网关
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) — Anthropic 官方 CLI
- [飞书开放平台](https://open.feishu.cn/) — 飞书 Bot API
- [lark-oapi](https://github.com/larksuite/oapi-sdk-python) — 飞书 Python SDK

## License

MIT
