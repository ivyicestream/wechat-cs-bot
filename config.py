import os


class Config:
    """全配置，所有值从环境变量读取"""

    # ── 企业微信 ──
    wechat_corp_id: str = os.environ.get("WECHAT_CORP_ID", "")
    wechat_agent_id: str = os.environ.get("WECHAT_AGENT_ID", "")
    wechat_secret: str = os.environ.get("WECHAT_SECRET", "")
    wechat_token: str = os.environ.get("WECHAT_TOKEN", "")
    wechat_aes_key: str = os.environ.get("WECHAT_AES_KEY", "")

    # ── DeepSeek ──
    deepseek_api_key: str = os.environ.get("DEEPSEEK_API_KEY", "")
    deepseek_base_url: str = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    deepseek_model: str = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

    # ── 客服话术 ──
    system_prompt: str = os.environ.get(
        "SYSTEM_PROMPT",
        "你是一个专业的客服助手。请用中文友好、耐心地回答客户的问题。"
        "回答要简洁明了、有帮助。如果不知道答案，请如实告知，不要编造。"
    )

    # ── 会话管理 ──
    session_ttl: int = int(os.environ.get("SESSION_TTL", "600"))
    max_history: int = int(os.environ.get("MAX_HISTORY", "10"))


config = Config()
