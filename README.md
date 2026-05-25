# 企业微信客服助手

在外部客户群里 @机器人 即可触发自动回复，基于 DeepSeek API。

## 架构

```
客户群里 @智能客服
    ↓
企业微信回调 → Railway 上的 FastAPI 服务
    ↓
DeepSeek API → 生成回复
    ↓
企业微信 API → 回复到群里（@提问者）
```

## 快速部署（Railway）

### 1. 准备环境变量

| 变量 | 获取位置 |
|------|---------|
| `WECHAT_CORP_ID` | 企业微信后台 → 我的企业 → 企业ID |
| `WECHAT_AGENT_ID` | 应用管理 → 你的自建应用 → AgentId |
| `WECHAT_SECRET` | 应用详情 → Secret |
| `WECHAT_TOKEN` | 功能 → 接收消息 → 自定义 Token |
| `WECHAT_AES_KEY` | 功能 → 接收消息 → 随机获取 EncodingAESKey |
| `DEEPSEEK_API_KEY` | [platform.deepseek.com](https://platform.deepseek.com) → API Keys |

### 2. 一键部署

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new?template=https://github.com/你的用户名/wechat-cs-bot)

**或手动部署：**

```bash
# 1. 把代码推到 GitHub 仓库
git init && git add . && git commit -m "init"
# 2. 在 Railway Dashboard → New Project → Deploy from GitHub repo
# 3. 在 Railway 项目设置填入所有环境变量
# 4. 部署后得到 https://xxx.up.railway.app 域名
```

### 3. 配置企业微信

1. 在自建应用 → **功能** → **接收消息** 中填入：
   - URL: `https://你的域名.up.railway.app/webhook`
   - Token: 和上面 `WECHAT_TOKEN` 一致
   - EncodingAESKey: 和上面 `WECHAT_AES_KEY` 一致
2. 点击保存 → 提示"URL验证成功"
3. **将应用添加到外部客户群**：在企业微信客户端 → 打开群聊 → 群管理 → 添加机器人 → 选择你的应用

### 4. 使用

客户在群里发：**@你的应用名 我的订单怎么还没到？**

机器人自动回复，并 @提问者。

## 本地开发

```bash
# 安装依赖
pip install -r requirements.txt

# 复制环境变量并填写
cp .env.example .env

# 启动（需要 ngrok 暴露公网）
uvicorn main:app --reload --port 8000

# 另一个终端：暴露公网
ngrok http 8000
# 把 https://xxx.ngrok.io/webhook 填到企微后台
```

## 扩展

- **知识库 RAG**：后续接入向量数据库，让 AI 基于你的文档回答问题
- **转人工**：检测到特定关键词时，通过企业微信 API 通知人工客服
- **Redis 持久化**：替换 `session.py` 的内存存储为 Redis，保障重启不丢上下文

## 注意事项

- 自建应用在**外部群**中只能收到被 @ 的消息，闲聊不会被捕获
- 企业微信 API 有频率限制（每分钟 60 次），本服务已做基础控制
- Railway 免费版每月 500 小时 + 512MB RAM，足够小规模客服使用
