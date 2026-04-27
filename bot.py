#!/usr/bin/env python3
"""
飞书 Claude Code Bot — 通过 AxonHub + Claude Code CLI 实现完整 Claude Code 能力
GitHub: https://github.com/<your-username>/feishu-claude-code-bot
"""

import json
import logging
import os
import subprocess
import threading
import time
import lark_oapi as lark
from lark_oapi.api.im.v1 import (
    CreateMessageRequest,
    CreateMessageRequestBody,
    CreateMessageReactionRequest,
    CreateMessageReactionRequestBody,
    DeleteMessageReactionRequest,
)

# ============================================================
# 配置（通过环境变量或默认值）
# ============================================================
FEISHU_APP_ID = os.getenv("FEISHU_APP_ID", "")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET", "")
AXONHUB_API_KEY = os.getenv("AXONHUB_API_KEY", "")
AXONHUB_BASE_URL = os.getenv("AXONHUB_BASE_URL", "http://localhost:8090/anthropic")
CLAUDE_USER = os.getenv("CLAUDE_USER", "claude-user")
WORK_DIR = os.getenv("CLAUDE_WORK_DIR", "/home/claude-user/Claude Projects")

# ============================================================
# 日志
# ============================================================
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("feishu-claude-code-bot")

# ============================================================
# 飞书客户端
# ============================================================
lark_client = lark.Client.builder() \
    .app_id(FEISHU_APP_ID) \
    .app_secret(FEISHU_APP_SECRET) \
    .log_level(lark.LogLevel.INFO) \
    .build()

# ============================================================
# 消息去重（60秒窗口）
# ============================================================
processed_messages = {}
DEDUP_WINDOW = 60


def is_duplicate(message_id: str) -> bool:
    now = time.time()
    expired = [k for k, v in processed_messages.items() if now - v > DEDUP_WINDOW]
    for k in expired:
        del processed_messages[k]
    if message_id in processed_messages:
        return True
    processed_messages[message_id] = now
    return False


# ============================================================
# 工作目录管理
# ============================================================
def get_work_dir(chat_id: str) -> str:
    work_dir = os.path.join(WORK_DIR, f"chat_{chat_id[-8:]}")
    os.makedirs(work_dir, exist_ok=True)
    return work_dir


# ============================================================
# 飞书 API 封装
# ============================================================
def add_reaction(message_id: str, emoji: str) -> str:
    """添加表情回复，返回 reaction_id"""
    req = CreateMessageReactionRequest.builder().message_id(message_id).request_body(
        CreateMessageReactionRequestBody.builder()
        .reaction_type({"emoji_type": emoji})
        .build()
    ).build()
    resp = lark_client.im.v1.message_reaction.create(req)
    if resp.success():
        return resp.data.reaction_id
    logger.error(f"添加表情失败: {resp.code} {resp.msg}")
    return ""


def remove_reaction(message_id: str, reaction_id: str):
    """删除表情回复"""
    req = DeleteMessageReactionRequest.builder() \
        .message_id(message_id) \
        .reaction_id(reaction_id) \
        .build()
    resp = lark_client.im.v1.message_reaction.delete(req)
    if not resp.success():
        logger.error(f"删除表情失败: {resp.code} {resp.msg}")


def send_feishu(chat_id: str, text: str) -> str:
    """发送文本消息，返回 message_id"""
    content = json.dumps({"text": text}, ensure_ascii=False)
    req = CreateMessageRequest.builder().receive_id_type("chat_id").request_body(
        CreateMessageRequestBody.builder()
        .receive_id(chat_id)
        .msg_type("text")
        .content(content)
        .build()
    ).build()
    resp = lark_client.im.v1.message.create(req)
    if resp.success():
        return resp.data.message_id
    logger.error(f"发送失败: {resp.code} {resp.msg}")
    return ""


# ============================================================
# Claude Code CLI 调用
# ============================================================
def call_claude_code_stream(chat_id: str, user_message: str, user_msg_id: str):
    """流式调用 Claude Code，实时发送步骤消息"""
    work_dir = get_work_dir(chat_id)
    escaped_msg = user_message.replace("'", "'\\''")

    shell_cmd = (
        f"cd '{work_dir}' && "
        f"ANTHROPIC_API_KEY='{AXONHUB_API_KEY}' "
        f"ANTHROPIC_BASE_URL='{AXONHUB_BASE_URL}' "
        f"claude -p '{escaped_msg}' "
        f"--dangerously-skip-permissions "
        f"--output-format stream-json "
        f"--verbose "
        f"--max-turns 15"
    )

    # 添加思考表情
    thinking_reaction = add_reaction(user_msg_id, "THINKING")
    tool_steps = []
    step_count = 0
    final_text = ""

    try:
        process = subprocess.Popen(
            ["sudo", "-u", CLAUDE_USER, "bash", "-c", shell_cmd],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1
        )

        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue

            etype = event.get("type", "")

            # 解析思考过程和工具调用
            if etype == "assistant":
                msg = event.get("message", {})
                for block in msg.get("content", []):
                    if block.get("type") == "tool_use":
                        step_count += 1
                        tool_name = block.get("name", "")
                        tool_input = block.get("input", {})
                        if tool_name == "Bash":
                            cmd = tool_input.get("command", "")[:80]
                            tool_steps.append(f"⚙️ `{cmd}`")
                            send_feishu(chat_id, f"⚙️ 步骤{step_count}: `{cmd}`")
                        elif tool_name == "Write":
                            fp = os.path.basename(tool_input.get("file_path", ""))
                            tool_steps.append(f"📝 `{fp}`")
                            send_feishu(chat_id, f"📝 步骤{step_count}: 写入 `{fp}`")
                        elif tool_name == "Read":
                            fp = os.path.basename(tool_input.get("file_path", ""))
                            tool_steps.append(f"📖 `{fp}`")
                            send_feishu(chat_id, f"📖 步骤{step_count}: 读取 `{fp}`")
                        else:
                            tool_steps.append(f"🔧 {tool_name}")
                            send_feishu(chat_id, f"🔧 步骤{step_count}: {tool_name}")

            elif etype == "result":
                final_text = event.get("result", "")

        process.wait()

        # 完成：删除思考表情，添加完成表情
        if thinking_reaction:
            remove_reaction(user_msg_id, thinking_reaction)
        add_reaction(user_msg_id, "DONE")

        # 发送最终结果
        summary = "✅ 完成"
        if tool_steps:
            summary += f"\n📋 {' → '.join(tool_steps)}"
        if final_text:
            summary += f"\n\n{final_text}"
        send_feishu(chat_id, summary)

    except subprocess.TimeoutExpired:
        process.kill()
        if thinking_reaction:
            remove_reaction(user_msg_id, thinking_reaction)
        add_reaction(user_msg_id, "TIMEOUT")
        send_feishu(chat_id, "⏰ 超时（3分钟）")
    except Exception as e:
        logger.error(f"异常: {e}", exc_info=True)
        if thinking_reaction:
            remove_reaction(user_msg_id, thinking_reaction)
        send_feishu(chat_id, f"❌ 错误: {e}")


# ============================================================
# 消息处理
# ============================================================
def extract_text(content: str) -> str:
    try:
        return json.loads(content).get("text", "").strip()
    except Exception:
        return content.strip()


def handle_message(data: lark.im.v1.P2ImMessageReceiveV1) -> None:
    try:
        msg = data.event.message
        if msg.message_type != "text":
            return

        message_id = msg.message_id
        text = extract_text(msg.content)
        if not text:
            return

        if is_duplicate(message_id):
            logger.info(f"跳过重复: {message_id}")
            return

        chat_id = msg.chat_id
        logger.info(f"收到: {text[:60]}")

        # 特殊命令
        if text in ("/clear", "清除对话"):
            work_dir = get_work_dir(chat_id)
            subprocess.run(["rm", "-rf", work_dir], timeout=5)
            os.makedirs(work_dir, exist_ok=True)
            send_feishu(chat_id, "🔄 已清除")
            return

        if text in ("/help", "帮助"):
            send_feishu(chat_id, "🤖 Claude Code Bot\n直接发消息即可，/clear 清除上下文")
            return

        # 在新线程中处理，避免阻塞
        threading.Thread(
            target=call_claude_code_stream,
            args=(chat_id, text, message_id)
        ).start()

    except Exception as e:
        logger.error(f"异常: {e}", exc_info=True)


# ============================================================
# 启动
# ============================================================
if __name__ == "__main__":
    logger.info(f"启动: App={FEISHU_APP_ID} WorkDir={WORK_DIR}")
    os.makedirs(WORK_DIR, exist_ok=True)

    handler = (
        lark.EventDispatcherHandler.builder("", "")
        .register_p2_im_message_receive_v1(handle_message)
        .build()
    )
    ws = lark.ws.Client(
        FEISHU_APP_ID,
        FEISHU_APP_SECRET,
        event_handler=handler,
        log_level=lark.LogLevel.INFO,
    )
    ws.start()
