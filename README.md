# 高中信息技术智能辅导系统

> 基于大语言模型的多智能体协同高中信息技术学业水平考试智能辅导平台  
> 面向曲靖农校综合高中生，覆盖 10 大考点，支持学生/教师/管理员三端

---

## 系统架构

```
┌────────────────────────────────────────────────────────────┐
│                     前端（Vue 3 + TypeScript）               │
│  学生端：学习总览 | AI对话 | 知识考点 | 练习刷题 | 学习路径  │
│  教师端：教学总览 | 班级管理 | 学情分析 | 作业管理           │
│  管理端：系统概览 | 用户管理 | 知识库 | 智能体配置 | 日志    │
└────────────────────────┬───────────────────────────────────┘
                         │ HTTP / REST API
┌────────────────────────▼───────────────────────────────────┐
│                   后端（FastAPI + Python）                   │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              调度智能体（Dispatch Agent）              │  │
│  │          统一入口 → 智能路由到专业智能体               │  │
│  └──────┬─────────────┬──────────────┬──────────────────┘  │
│         │             │              │                      │
│  ┌──────▼──┐   ┌──────▼──┐   ┌──────▼──┐                   │
│  │学习智能体│   │教学智能体│   │系统智能体│                   │
│  │个性化学习│   │学情分析  │   │权限管理  │                   │
│  │路径规划  │   │作业批改  │   │系统监控  │                   │
│  └─────────┘   └─────────┘   └─────────┘                   │
│                                                             │
│  数据层：MySQL（主库）| Redis（缓存）| ChromaDB（向量库）    │
└────────────────────────┬───────────────────────────────────┘
                         │
                ┌────────▼────────┐
                │  Ollama（本地LLM）│
                │  qwen3:30b 模型   │
                └─────────────────┘
```

---

## 快速启动

### 一、环境要求

| 组件 | 版本 | 说明 |
|------|------|------|
| Python | 3.11.x | 推荐 3.11（3.14 有兼容性问题） |
| Node.js | 18+ | 前端构建 |
| MySQL | 8.0 | 主数据库 |
| Ollama | 最新版 | 本地 LLM 推理引擎 |
| Docker | 可选 | 运行 MySQL/Redis/ChromaDB |

### 二、启动基础服务（Docker）

```bash
# 在项目根目录
docker-compose up -d
```

这会启动：MySQL(3306)、Redis(6379)、ChromaDB(8001)、MinIO(9000)

### 三、配置 Ollama 大模型

```powershell
# Windows: 设置监听所有接口
$env:OLLAMA_HOST = "0.0.0.0:11434"
ollama serve

# 新终端拉取模型（约 20GB，请确保磁盘空间）
ollama pull qwen3:30b

# 或使用更小的模型（推荐开发/测试用）
ollama pull qwen2.5:7b
```

> 若使用小模型，需修改 `backend/.env` 中的 `OLLAMA_MODEL=qwen2.5:7b`

### 四、启动后端

```powershell
cd backend

# 复制并编辑配置文件
copy .env.example .env
# 编辑 .env，填写 MySQL 密码等

# 使用 Python 3.11（推荐）
$py = 'C:\Users\admin\.workbuddy\binaries\python\versions\3.11.9\python.exe'

# 安装依赖
& $py -m pip install -r requirements.txt

# 初始化数据库（创建表 + 导入初始数据）
& $py scripts/init_data.py

# 启动服务
& $py -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端 API 文档：http://localhost:8000/api/docs

### 五、启动前端

```powershell
cd frontend

npm install
npm run dev
```

前端地址：http://localhost:5173

---

## 测试账号

| 账号 | 密码 | 角色 |
|------|------|------|
| `student01` | `student123` | 学生 |
| `teacher01` | `teacher123` | 教师 |
| `admin` | `admin123456` | 管理员 |

---

## 10 大考点

| 编号 | 考点名称 |
|------|----------|
| 1 | 数据、信息与知识 |
| 2 | 数据采集、编码与分析 |
| 3 | 人工智能及应用 |
| 4 | 信息社会 |
| 5 | 信息系统组成与支撑技术 |
| 6 | 传感与控制、物联网技术 |
| 7 | 信息系统的安全 |
| 8 | 算法与问题解决 |
| 9 | Python 基础知识 |
| 10 | Python 第三方库 |

---

## 项目结构

```
gzxxjsits/
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── agents/             # 四大智能体
│   │   │   ├── dispatch_agent.py   # 调度智能体（LangGraph）
│   │   │   ├── learning_agent.py   # 学习智能体
│   │   │   ├── teaching_agent.py   # 教学智能体
│   │   │   └── system_agent.py     # 系统智能体
│   │   ├── api/routes/         # REST API 路由
│   │   ├── models/             # Tortoise ORM 模型
│   │   ├── services/           # 业务服务（LLM、向量库）
│   │   └── core/               # 核心配置（安全、依赖注入）
│   ├── scripts/
│   │   └── init_data.py        # 数据库初始化脚本
│   ├── .env                    # 环境变量（勿提交！）
│   └── requirements.txt
├── frontend/                   # Vue 3 + TypeScript 前端
│   ├── src/
│   │   ├── views/
│   │   │   ├── auth/           # 登录/注册
│   │   │   ├── layouts/        # 三端布局组件
│   │   │   ├── student/        # 学生端（6个页面）
│   │   │   ├── teacher/        # 教师端（4个页面）
│   │   │   └── admin/          # 管理端（5个页面）
│   │   ├── stores/auth.ts      # Pinia 认证状态
│   │   ├── api/                # Axios API 封装
│   │   └── router/index.ts     # Vue Router 路由守卫
│   └── package.json
├── docker-compose.yml          # 基础服务（MySQL/Redis/ChromaDB）
└── README.md
```

---

## 常见问题

**Q: 后端启动报 MySQL 连接失败？**  
A: 确保 Docker 服务已启动，或手动创建数据库 `gzxxjsits` 并修改 `.env` 密码。

**Q: AI 对话无响应或超时？**  
A: 检查 Ollama 是否运行（`ollama list`），确认 `OLLAMA_HOST=0.0.0.0:11434`。

**Q: 首次登录无法加载章节数据？**  
A: 先运行 `python scripts/init_data.py` 初始化知识点数据。

**Q: Python 3.14 安装依赖失败？**  
A: 使用 Python 3.11，路径：`C:\Users\admin\.workbuddy\binaries\python\versions\3.11.9\python.exe`
