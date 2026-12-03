# BluePath · 求职管理工作台

BluePath 是面向个人求职流程的全栈工作台，将岗位收集、申请跟进、面试记录和复盘整理连接成连续的工作流。项目采用 Vue 3 与 FastAPI 构建，使用 SQLite 持久化数据，并支持通过 DeepSeek 生成结构化的面试复盘。

> 当前版本支持本机多账号使用，岗位、面试与复盘按账号隔离。前后端默认仅监听本机地址；公开部署前仍需补充 HTTPS、请求限流、CSRF 防护和密码找回等生产环境能力。

从旧版本地数据库升级时，**首个注册账号**会接收此前未分配账号的岗位与面试记录；后续注册账号只看到自己的数据。

## 核心功能

| 模块 | 功能说明 |
| --- | --- |
| 账号系统 | 支持注册、登录与退出；使用服务端会话和 HttpOnly Cookie 保持登录状态，密码以 PBKDF2 哈希保存。 |
| 个人中心 | 展示账号资料、岗位总数、进行中申请、面试记录、录用结果和下一步事项。 |
| 顶部快捷入口 | 日期入口查看今日日程，消息入口查看近期面试与到期行动，头像入口进入个人中心或退出。 |
| 工作台 | 汇总目标岗位、进行中申请、面试记录和录用结果；展示最近更新的岗位与即将到来的面试。 |
| 申请看板 | 按「收藏 → 已投递 → 面试中 → 已录用 / 已结束」管理申请。支持新增、编辑、删除、搜索和拖动卡片更新阶段。 |
| 岗位档案 | 记录公司、岗位、地点、薪资、来源、链接、岗位要求、优先级、投递日期及下一步行动。 |
| 面试日程 | 将面试关联到岗位，记录轮次、时间、方式、问题、回答、补充笔记和自评分。 |
| AI 面试复盘 | 基于指定面试的原始记录，生成概述、保留做法、改进方向、行动项和后续追问；结果保存到该面试记录中。 |
| 数据洞察 | 展示申请阶段分布与求职推进率。 |
| 数据导出 | 将岗位记录导出为 CSV，便于本地归档或进一步分析。 |

### 设计亮点

- **连续的数据链路**：岗位与面试采用关联数据模型，复盘直接绑定具体面试，避免记录散落在不同工具中。
- **可追溯的 AI 输入**：生成复盘前展示原始问题、回答和笔记；提示词约束模型只根据已记录内容分析，并在信息不足时指出缺口。
- **明确的降级体验**：未配置模型密钥时，仍可使用标注为「本地整理预览」的规则整理结果，不会将其伪装成模型分析。
- **本地数据与密钥边界**：数据库文件和 `.env` 被 Git 忽略；模型密钥由 FastAPI 服务端读取，不进入前端构建产物。
- **账号级数据隔离**：岗位、面试及 AI 复盘的读写均绑定当前登录用户，跨账号访问返回不存在。
- **响应式交互**：浅蓝色视觉系统覆盖桌面与窄屏布局，包含申请看板、状态反馈和结构化复盘页面。

## 技术栈

| 层级 | 技术 | 用途 |
| --- | --- | --- |
| 前端 | Vue 3、Vite、JavaScript、原生 CSS、Lucide Vue | 单页应用、交互状态、响应式界面与图标 |
| 后端 | Python、FastAPI、Pydantic、PBKDF2 | REST API、请求校验、账号与业务逻辑 |
| 数据 | SQLite | 岗位、面试和复盘结果的本地持久化 |
| AI | DeepSeek Chat Completions、JSON 输出模式、httpx | 结构化面试复盘 |
| 工程 | npm、Python venv、Git | 依赖管理、隔离运行环境与版本控制 |

## 系统结构

```mermaid
flowchart LR
    UI[Vue 3 前端] -->|/api| API[FastAPI 服务]
    API --> DB[(SQLite)]
    API -->|仅生成复盘时| AI[DeepSeek API]
```

```text
.
├── frontend/
│   ├── public/bluepath-logo.png # 品牌 Logo 与浏览器图标
│   ├── src/App.vue         # 页面、业务交互与状态管理
│   ├── src/style.css       # 视觉系统与响应式样式
│   └── vite.config.js      # 开发服务器与 API 代理
├── backend/
│   ├── app.py              # 数据模型、REST API 与 AI 复盘逻辑
│   ├── smoke_test.py       # 关键业务链路检查
│   ├── requirements.txt    # Python 依赖
│   └── .env.example        # 环境变量模板
└── DESIGN.md               # 产品流程、模块职责与设计边界
```

### 数据与接口

`users` 保存账号信息；`sessions` 保存会话令牌的哈希和有效期；`applications` 与 `interviews` 按 `user_id` 隔离。面试通过 `application_id` 关联岗位，并保存原始笔记与复盘 JSON。删除岗位时，关联面试由数据库外键级联删除。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| `GET` | `/api/health` | 健康检查与 AI 配置状态 |
| `POST` | `/api/auth/register`、`/api/auth/login`、`/api/auth/logout` | 注册、登录与登出 |
| `GET` | `/api/auth/me` | 获取当前账号 |
| `GET` / `POST` | `/api/applications` | 查询和新增岗位 |
| `PATCH` / `DELETE` | `/api/applications/{id}` | 更新和删除岗位 |
| `GET` / `POST` | `/api/interviews` | 查询和新增面试 |
| `PATCH` / `DELETE` | `/api/interviews/{id}` | 更新和删除面试 |
| `POST` | `/api/ai/review` | 生成并保存指定面试的复盘 |

FastAPI 交互式接口文档在服务启动后可通过 `http://127.0.0.1:8010/docs` 查看。

## 本地运行

要求：Node.js 20+、Python 3.11+。以下命令使用 PowerShell，在项目根目录执行。

### 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8010 --reload
```

如需启用 DeepSeek，在 `backend/.env` 中填写 `DEEPSEEK_API_KEY`。默认模型为 `deepseek-flash`，可通过 `DEEPSEEK_MODEL` 修改。不配置密钥时，应用使用本地整理预览。

### 启动前端

在另一个终端、项目根目录执行：

```powershell
cd frontend
npm ci
npm run dev
```

打开 `http://127.0.0.1:5174`。Vite 会将 `/api` 请求代理到本机后端。

## 验证

```powershell
# frontend/
npm run build

# backend/
.\.venv\Scripts\python.exe smoke_test.py
```

接口检查覆盖注册、登录、登出、跨账号访问拦截、岗位新增、状态更新、面试关联、无密钥复盘生成与关联记录删除。实际 DeepSeek 请求需要有效密钥，未包含在自动化检查中。

## 数据与安全说明

- `.env`、SQLite 数据库、虚拟环境和前端构建产物不纳入版本控制。
- AI 复盘会将所选面试的公司、岗位、问题、回答和笔记发送到配置的模型服务；使用前应确认内容适合交由第三方处理。
- 复盘是基于用户记录生成的整理与建议，不代表真实招聘反馈。
- 已有账号登录和数据隔离，但尚无密码找回、邮件验证或云端同步；公开部署前还需进行生产环境安全加固。

## 后续方向

密码找回与邮箱验证、岗位要求与技能匹配、面试复盘历史版本、站外通知、浏览器一键保存岗位、更多维度的数据分析。

更多产品与交互设计见 [DESIGN.md](DESIGN.md)。
