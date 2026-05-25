"""
企业微信服务端 API 封装
"""
import time
import httpx
from config import config


class WeChatAPI:
    """调用企业微信 API 发送消息"""

    BASE_URL = "https://qyapi.weixin.qq.com"

    def __init__(self):
        self._access_token = ""
        self._token_expires_at = 0.0

    # ────────── Token ──────────

    async def _get_token(self) -> str:
        if time.time() < self._token_expires_at and self._access_token:
            return self._access_token
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.BASE_URL}/cgi-bin/gettoken",
                params={
                    "corpid": config.wechat_corp_id,
                    "corpsecret": config.wechat_secret,
                },
            )
            data = resp.json()
            if data.get("errcode") != 0:
                raise RuntimeError(f"获取 access_token 失败: {data}")
            self._access_token = data["access_token"]
            self._token_expires_at = time.time() + data.get("expires_in", 7200) - 300
            return self._access_token

    # ────────── 发送消息到群 ──────────

    async def send_text_to_group(self, chat_id: str, content: str) -> dict:
        """向企业微信群聊发送文本消息"""
        token = await self._get_token()
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/cgi-bin/appchat/send",
                params={"access_token": token},
                json={
                    "chatid": chat_id,
                    "msgtype": "text",
                    "text": {"content": content},
                    "safe": 0,
                },
            )
            return resp.json()
