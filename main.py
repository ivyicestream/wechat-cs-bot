"""
FastAPI 入口 — 企业微信客服助手
部署到 Railway / fly.io / 云函数
"""
import asyncio
import logging

from fastapi import FastAPI, Request, Query
from fastapi.responses import PlainTextResponse

from config import config
from crypto import WXBizMsgCrypt
from wechat_api import WeChatAPI
from llm import DeepSeekLLM
from session import session_mgr

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("wechat-cs")

app = FastAPI(title="企业微信客服助手")

# ── 启动时检查配置 ──
REQUIRED_ENV = [
    ("WECHAT_CORP_ID", config.wechat_corp_id),
    ("WECHAT_AGENT_ID", config.wechat_agent_id),
    ("WECHAT_SECRET", config.wechat_secret),
    ("WECHAT_TOKEN", config.wechat_token),
    ("WECHAT_AES_KEY", config.wechat_aes_key),
    ("DEEPSEEK_API_KEY", config.deepseek_api_key),
]
missing = [name for name, val in REQUIRED_ENV if not val]
if missing:
    logger.warning("缺失环境变量: %s — 服务启动后将报错", ", ".join(missing))
else:
    logger.info("所有环境变量已就绪")

# ── 全局组件 ──
crypto = WXBizMsgCrypt(
    token=config.wechat_token,
    encoding_aes_key=config.wechat_aes_key,
    corp_id=config.wechat_corp_id,
)
wechat_api = WeChatAPI()
llm = DeepSeekLLM()


# ===================== 路由 =====================

@app.get("/webhook")
async def verify_url(
    msg_signature: str = Query(alias="msg_signature"),
    timestamp: str = Query(),
    nonce: str = Query(),
    echostr: str = Query(),
):
    """企业微信 URL 验证（GET 请求）"""
    try:
        content = crypto.verify_url(msg_signature, timestamp, nonce, echostr)
        logger.info("URL验证成功")
        return PlainTextResponse(content)
    except Exception as e:
        logger.error("URL验证失败: %s", e)
        return PlainTextResponse("", status_code=403)


@app.post("/webhook")
async def handle_message(request: Request):
    """接收企业微信回调消息（POST 请求）"""
    body = await request.body()
    xml_text = body.decode("utf-8")

    msg_signature = request.query_params.get("msg_signature", "")
    timestamp = request.query_params.get("timestamp", "")
    nonce = request.query_params.get("nonce", "")

    try:
        msg = crypto.decrypt_message(xml_text, msg_signature, timestamp, nonce)
        logger.info(
            "收到消息 | 群:%s 用户:%s 内容:%s",
            msg.get("ChatId", "?"),
            msg.get("ActualNickName", "?"),
            msg.get("Content", "")[:60],
        )
    except Exception as e:
        logger.error("消息解密失败: %s", e)
        return PlainTextResponse("", status_code=200)

    # 异步处理，快速返回 200
    asyncio.create_task(_process_message(msg))
    return PlainTextResponse("")


# ===================== 业务逻辑 =====================

async def _process_message(msg: dict):
    """处理消息并回复"""
    msg_type = msg.get("MsgType", "")
    content = (msg.get("Content") or "").strip()
    chat_id = msg.get("ChatId", "")
    user_id = msg.get("ActualUserId") or msg.get("FromUserName", "")
    user_name = msg.get("ActualNickName", "用户")

    # 只处理群聊中的文本消息
    if msg_type != "text" or not chat_id:
        return

    # 去掉 @机器人 前缀
    text = content
    if text.startswith("@"):
        parts = text.split(" ", 1)
        text = parts[1].strip() if len(parts) > 1 else ""

    if not text:
        return  # 只有 @ 没有提问

    try:
        # 1. 记录用户消息 → 获取上下文
        session_mgr.add_message(chat_id, user_id, "user", text)
        messages = session_mgr.get_context(chat_id, user_id)

        # 2. 调用 DeepSeek
        reply = await llm.chat(messages)

        # 3. 记录助手回复
        session_mgr.add_message(chat_id, user_id, "assistant", reply)

        # 4. 回复到群里（@提问者）
        full_reply = f"@{user_name}\n{reply}"
        result = await wechat_api.send_text_to_group(chat_id, full_reply)

        if result.get("errcode") != 0:
            logger.error("发送消息失败: %s", result)
        else:
            logger.info("已回复 %s (%s)", user_name, chat_id)

    except Exception as e:
        logger.exception("处理消息异常")
        try:
            await wechat_api.send_text_to_group(
                chat_id,
                f"@{user_name}\n抱歉，我现在无法处理您的问题，请稍后再试 🙏",
            )
        except Exception:
            pass


@app.get("/health")
async def health():
    return {"status": "ok", "config_ok": len(missing) == 0}
