"""
企业微信消息加解密 (WXBizMsgCrypt)
参考: https://developer.work.weixin.qq.com/document/path/90968
"""
import base64
import hashlib
import random
import string
import struct
import xml.etree.ElementTree as ET
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding as sym_padding


class WXBizMsgCrypt:
    """企业微信消息加解密"""

    def __init__(self, token: str, encoding_aes_key: str, corp_id: str):
        self.token = token
        self.corp_id = corp_id
        # EncodingAESKey 是 43 位 base64 编码，补 "=" 后解码得 32 字节 AES-256 密钥
        self.aes_key = base64.b64decode(encoding_aes_key + "=")

    # ────────────── 工具方法 ──────────────

    def _sha1(self, *args) -> str:
        """参数排序后做 SHA1 签名"""
        sorted_str = "".join(sorted(args))
        return hashlib.sha1(sorted_str.encode("utf-8")).hexdigest()

    # ────────────── URL 验证 ──────────────

    def verify_url(self, msg_signature: str, timestamp: str, nonce: str, echostr: str) -> str:
        """验证 GET 请求的 URL，返回解密后的 echostr"""
        sig = self._sha1(self.token, timestamp, nonce, echostr)
        if sig != msg_signature:
            raise ValueError(f"签名验证失败: {sig} != {msg_signature}")
        return self._decrypt(echostr)

    # ────────────── 消息解密 ──────────────

    def decrypt_message(self, encrypted_xml: str, msg_signature: str, timestamp: str, nonce: str) -> dict:
        """解密 POST 请求体中的消息 XML"""
        root = ET.fromstring(encrypted_xml)
        encrypt_node = root.find("Encrypt")
        if encrypt_node is None or not encrypt_node.text:
            raise ValueError("XML 中缺少 Encrypt 节点")
        encrypted_data = encrypt_node.text

        # 验证签名
        sig = self._sha1(self.token, timestamp, nonce, encrypted_data)
        if sig != msg_signature:
            raise ValueError(f"消息签名验证失败: {sig} != {msg_signature}")

        raw = self._decrypt(encrypted_data)
        return self._parse_xml_to_dict(raw)

    # ────────────── 消息加密 ──────────────
    # （当前方案不通过 HTTP 响应回复，留作备用）

    def encrypt_message(self, reply_xml: str, timestamp: str, nonce: str) -> str:
        """加密待回复的消息（备用）"""
        encrypted = self._encrypt(reply_xml)
        sig = self._sha1(self.token, timestamp, nonce, encrypted)
        return f"""<xml>
<Encrypt><![CDATA[{encrypted}]]></Encrypt>
<MsgSignature><![CDATA[{sig}]]></MsgSignature>
<TimeStamp><![CDATA[{timestamp}]]></TimeStamp>
<Nonce><![CDATA[{nonce}]]></Nonce>
</xml>"""

    # ────────────── 加解密核心 ──────────────

    def _decrypt(self, encrypted_text: str) -> str:
        """AES-256-CBC 解密 → 提取 XML 明文"""
        raw = base64.b64decode(encrypted_text)
        iv = self.aes_key[:16]
        cipher = Cipher(algorithms.AES(self.aes_key), modes.CBC(iv))
        decryptor = cipher.decryptor()
        decrypted = decryptor.update(raw) + decryptor.finalize()

        # 去除 PKCS7 填充
        pad_len = decrypted[-1]
        if pad_len < 1 or pad_len > 32:
            raise ValueError("无效的 PKCS7 填充")
        decrypted = decrypted[:-pad_len]

        # 解析: [16字节随机串][4字节网络序长度][内容][corp_id]
        content_len = struct.unpack_from("!I", decrypted, 16)[0]
        content = decrypted[20:20 + content_len].decode("utf-8")
        receive_id = decrypted[20 + content_len:].decode("utf-8")

        if receive_id != self.corp_id:
            raise ValueError(f"接收方 ID 不匹配: {receive_id} != {self.corp_id}")

        return content

    def _encrypt(self, text: str) -> str:
        """AES-256-CBC 加密"""
        rand_str = "".join(random.choices(string.ascii_letters + string.digits, k=16))
        content_bytes = text.encode("utf-8")
        corp_bytes = self.corp_id.encode("utf-8")

        raw = rand_str.encode("utf-8")
        raw += struct.pack("!I", len(content_bytes))
        raw += content_bytes
        raw += corp_bytes

        padder = sym_padding.PKCS7(256).padder()
        padded = padder.update(raw) + padder.finalize()

        iv = self.aes_key[:16]
        cipher = Cipher(algorithms.AES(self.aes_key), modes.CBC(iv))
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(padded) + encryptor.finalize()

        return base64.b64encode(encrypted).decode("utf-8")

    # ────────────── 辅助 ──────────────

    @staticmethod
    def _parse_xml_to_dict(xml_text: str) -> dict:
        root = ET.fromstring(xml_text)
        return {child.tag: child.text for child in root}
