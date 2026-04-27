#!/bin/bash
# Feishu Claude Code Bot - 一键部署脚本
set -e

echo "=========================================="
echo "  🤖 Feishu Claude Code Bot 安装脚本"
echo "=========================================="
echo ""

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 检查 root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}请使用 root 运行此脚本${NC}"
    exit 1
fi

# 检查 .env
if [ ! -f .env ]; then
    echo -e "${YELLOW}未找到 .env 文件，正在从模板创建...${NC}"
    cp .env.example .env
    echo -e "${YELLOW}请编辑 .env 文件填入你的配置：${NC}"
    echo "  nano .env"
    echo ""
    read -p "配置完成后按 Enter 继续..."
fi

# 加载环境变量
source .env

# 检查必要配置
if [ "$FEISHU_APP_ID" = "cli_xxxxxxxxxxxxxxxxx" ]; then
    echo -e "${RED}请先在 .env 中配置 FEISHU_APP_ID${NC}"
    exit 1
fi

echo -e "${GREEN}[1/4] 安装系统依赖...${NC}"
apt-get update -qq
apt-get install -y -qq python3 python3-pip sudo

echo -e "${GREEN}[2/4] 安装 Python 依赖...${NC}"
pip3 install lark-oapi requests --break-system-packages -q

echo -e "${GREEN}[3/4] 创建 claude-user...${NC}"
if ! id -u claude-user &>/dev/null; then
    useradd -m -s /bin/bash claude-user
    echo "  用户已创建"
else
    echo "  用户已存在"
fi

# 确保 Claude Code 可用
if ! command -v claude &> /dev/null; then
    echo -e "${YELLOW}  Claude Code 未安装，请先安装：${NC}"
    echo "  npm install -g @anthropic-ai/claude-code"
    exit 1
fi

# 创建工作目录
mkdir -p "$CLAUDE_WORK_DIR"
chown -R claude-user:claude-user /home/claude-user/

echo -e "${GREEN}[4/4] 安装 Systemd 服务...${NC}"
cat > /etc/systemd/system/feishu-claude-bot.service << EOF
[Unit]
Description=Feishu Claude Code Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$(pwd)
ExecStart=$(which python3) $(pwd)/bot.py
Restart=always
RestartSec=10
EnvironmentFile=$(pwd)/.env

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable feishu-claude-bot
systemctl start feishu-claude-bot

echo ""
echo "=========================================="
echo -e "  ${GREEN}✅ 安装完成！${NC}"
echo "=========================================="
echo ""
echo "📋 后续步骤："
echo "  1. 在飞书开发者后台配置权限和事件订阅"
echo "  2. 发布应用"
echo "  3. 在飞书中搜索机器人名称，开始对话"
echo ""
echo "🔧 常用命令："
echo "  systemctl status feishu-claude-bot   # 查看状态"
echo "  journalctl -u feishu-claude-bot -f   # 查看日志"
echo "  systemctl restart feishu-claude-bot  # 重启服务"
echo ""
