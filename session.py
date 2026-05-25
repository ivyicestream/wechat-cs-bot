"""
对话上下文管理（内存版）
Railway 重启后上下文会丢失，但足够启动使用。
如需持久化，替换为 Redis 即可。
"""
import time
import threading
from typing import List, Dict, Optional
from config import config


class SessionManager:
    def __init__(self):
        self._sessions: Dict[str, dict] = {}
        self._lock = threading.Lock()

    def _key(self, chat_id: str, user_id: str) -> str:
        return f"{chat_id}:{user_id}"

    def get_context(self, chat_id: str, user_id: str) -> List[Dict]:
        """获取完整对话历史（含 system prompt）"""
        k = self._key(chat_id, user_id)
        with self._lock:
            sess = self._sessions.get(k)
            if not sess:
                return [{"role": "system", "content": config.system_prompt}]
            if time.time() - sess["last_active"] > config.session_ttl:
                del self._sessions[k]
                return [{"role": "system", "content": config.system_prompt}]
            sess["last_active"] = time.time()
            return sess["messages"]

    def add_message(self, chat_id: str, user_id: str, role: str, content: str):
        k = self._key(chat_id, user_id)
        with self._lock:
            if k not in self._sessions:
                self._sessions[k] = {
                    "messages": [{"role": "system", "content": config.system_prompt}],
                    "last_active": time.time(),
                }
            sess = self._sessions[k]
            sess["messages"].append({"role": role, "content": content})
            sess["last_active"] = time.time()
            # 裁剪：保留 system + 最近 N 轮
            if len(sess["messages"]) > config.max_history + 1:
                sess["messages"] = (
                    [sess["messages"][0]] + sess["messages"][-(config.max_history):]
                )

    def clear(self, chat_id: str, user_id: str):
        k = self._key(chat_id, user_id)
        with self._lock:
            self._sessions.pop(k, None)


session_mgr = SessionManager()
