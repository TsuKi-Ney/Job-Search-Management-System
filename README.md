# 蓝途 · 求职管理工作台

一个面向个人求职过程的全栈作品：管理岗位、安排面试、沉淀复盘，并可通过 DeepSeek 生成结构化的面试复盘。界面以浅蓝色为主，支持桌面和手机宽度。

## 已实现

- 申请看板：新增、编辑、删除、搜索岗位；拖动卡片更新阶段；记录优先级、薪资、来源、JD、下一步行动。
- 面试日程：关联目标岗位，记录轮次、时间、方式、问题、回答、笔记和自评分。
- AI 复盘：基于面试原始记录生成亮点、薄弱点、下一步行动和追问；结果保存到 SQLite。没有 API Key 时生成明确标注的本地整理预览。
- 数据概览：阶段分布、推进率、最近申请、即将到来的面试。
- CSV 导出：导出岗位数据，供个人留存。

## 技术结构

`frontend/`：Vue 3 + Vite + 原生 CSS + Lucide 图标。

`backend/`：FastAPI + SQLite + httpx。DeepSeek 密钥只由后端环境变量读取，浏览器不会拿到密钥。

当前是**单用户本地版**，默认仅监听 `127.0.0.1`。不要直接将其暴露到公网；公开部署前需要加入用户认证、数据隔离、访问限制和正式数据库。

## 本地启动

要求：Node.js 20+，Python 3.11+。

先启动后端（PowerShell）：

```powershell
cd 'E:\vs code_study\求职管理工作台\backend'
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# 在 .env 中填入你新生成的 DEEPSEEK_API_KEY；没有密钥也可以先体验本地整理预览
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8010 --reload
```

另开一个终端启动前端：

```powershell
cd 'E:\vs code_study\求职管理工作台\frontend'
npm install
npm run dev
```

打开 `http://127.0.0.1:5174`。API 文档位于 `http://127.0.0.1:8010/docs`。

`.env` 和 `*.db` 已写入 `.gitignore`，请不要将真实密钥或求职隐私数据提交到 GitHub。

## AI 复盘使用建议

先在面试记录里填写真实问题、自己的回答和现场感受，再点击“生成面试复盘”。复盘是基于你提供的素材生成的建议，不能当作面试官的真实评价。发送前请检查是否包含不想交给第三方处理的信息。默认模型为 `deepseek-flash`，可在 `.env` 中修改 `DEEPSEEK_MODEL`。接口使用 DeepSeek 官方的 Chat Completions 与 JSON 输出模式。

## 作品集讲解重点

可以从“投递信息分散，面试结束后容易忘记细节”这一真实问题讲起，展示数据模型、拖动看板更新、面试与岗位关联、复盘结果持久化，以及为什么 AI 只处理用户自己填写的材料。后续可扩展账号体系、邮件提醒、浏览器扩展和岗位要求匹配。
