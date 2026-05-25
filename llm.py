"""
DeepSeek API 集成
"""
from typing import List, Dict
import httpx
from config import config


class DeepSeekLLM:
    def __init__(self):
        self.api_key = config.deepseek_api_key
        self.base_url = config.deepseek_base_url
        self.model = config.deepseek_model

    async def chat(self, messages: List[Dict]) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 2000,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            data = resp.json()
            if "error" in data:
                raise RuntimeError(f"DeepSeek API 错误: {data['error']}")
            return data["choices"][0]["message"]["content"]
