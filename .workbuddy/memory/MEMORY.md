# 项目长期记忆

## 高中信息技术智能辅导系统

**项目路径**: `i:/TXClaw/gzxxjsits`

### 技术栈
- **前端**: Vue 3 + TypeScript + Element Plus + Pinia + Vue Router 4 + Vite
- **后端**: Python FastAPI + Tortoise ORM + LangChain/LangGraph + Ollama
- **数据库**: MySQL 8.0（主库）、Redis（缓存）、ChromaDB（向量库，可选）
- **AI**: Ollama 本地推理，默认模型 qwen3.5:latest，嵌入模型 qwen3-embedding:latest

### Python 版本注意事项
- 系统安装了 Python 3.14（`D:\Python314\python.exe`），但 pydantic-core、tokenizers 在 3.14 上没有预编译轮子
- 后端必须使用 Python 3.11.9：`C:\Users\admin\.workbuddy\binaries\python\versions\3.11.9\python.exe`

### 四大智能体
1. **调度智能体** (dispatch_agent.py) - LangGraph StateGraph，负责路由分发
2. **学习智能体** (learning_agent.py) - 面向学生，个性化学习路径/练习生成
3. **教学智能体** (teaching_agent.py) - 面向教师，学情分析/作业批改
4. **系统智能体** (system_agent.py) - 面向管理员，权限/监控/配置

### 测试账号
- admin / admin123456
- teacher01 / teacher123
- student01 / student123

### 题库与知识点
- **题库总量**: 249道（243道云南省2021-2024真题 + 6道原有示例题）
- **有答案的题**: 142道（136道真题 + 6道示例题），107道真题暂无答案（2021秋季、2024年春/秋季）
- **知识点**: 30个（10大考点各3-4个子知识点），7个有PPT课件内容
- **导入脚本**: `scripts/import_exams.py`（真题）, `scripts/import_ppts.py`（PPT课件）, `scripts/fill_exam_answers.py`（填充真题答案）
- **关键约束**: 练习/考试/地图统计只使用有答案的题目（`.exclude(answer="").exclude(answer=None)`）

### 已实现功能（完整列表）
- 三角色登录/注册（JWT）
- 四大智能体（调度/学习/教学/系统，LangGraph StateGraph）—— 均已单例化
- AI对话答疑（苏格拉底式引导）—— **SSE流式输出**，逐字渲染
- AI生成题目**自动持久化**到Question表（source=ai_generated）
- route.query.q联动（从知识点页面跳转自动发送问题）
- 学习地图可视化（10大考点进度图）—— **N+1查询已优化**
- 练习刷题（选择题+即时反馈）
- **模拟考试**（随机组卷+倒计时+自动批改+班级排名）
- **错题本**（自动收集+考点筛选+重练模式）
- **Python在线编程**（Pyodide浏览器端沙箱，考点9&10练习）
- 学习进度追踪
- 学生画像
- 班级管理（创建/编辑/删除班级 + 成员添加/移除/搜索）
- 学生管理（创建/编辑/查看/删除/重置密码/搜索分页）
- 学生端班级（只读查看已分配班级，不能自主加退班级）
- 管理员班级管理（查看所有班级/分配学生到班级/移除学生）
- 作业管理（布置/提交/自动批改/AI反馈）
- 学情分析（成绩分布+薄弱点）
- 知识库管理
- 系统监控（用户/日志/智能体配置）—— **仪表盘动态读取AgentConfig**
- **教师端独立ChatView**（教学专属欢迎语和快捷话题）
- manage_user工具**权限校验**（非admin拒绝操作）

### 虚拟数据
- **脚本**: `scripts/generate_mock_data.py` — 一键生成演示数据
- **数据量**: 3教师 + 45学生 + 5班级 + 241练习 + 26作业 + 426提交 + 200日志 + 100对话
- **学生账号**: stu2025001~2025045 / 123456
- **MySQL**: 本地安装版本 8.0.42（非 Docker），localhost:3306
- **用户名**: root，**密码**: LAUFER1215yy
- **数据库名**: gzxxjsits（utf8mb4）
- **Redis**: 未安装/未运行（系统可降级运行，非必须）
- 密码已配置在 `backend/.env` 的 `MYSQL_PASSWORD` 字段

### 启动流程（简化版）
1. 确认 MySQL 80 服务运行中（系统已安装，无需 Docker）
2. 确认 Ollama 运行中（`OLLAMA_HOST=0.0.0.0:11434; ollama serve`）
3. 后端: `cd backend && ../.venv/Scripts/python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000`
4. 前端: `cd frontend && npm run dev`
5. 一键启动: `powershell -File start.ps1`（需要先修复脚本中的密码）

### 已修复的技术问题
- **passlib 兼容性**: `security.py` 已改为直接使用 bcrypt 库（passlib 与 bcrypt 4.0.1 不兼容）
- **aerich 模型**: 已从 tortoise_config.models 中移除
- **Vite IPv4**: 已添加 `host: '0.0.0.0'` 确保浏览器可访问
- **Tortoise ORM Q 对象**: `search_students` 中使用 `queryset1 | queryset2` 做 OR 查询在 Tortoise 中不支持，已改为 `Q(a, b) | Q(c, d)` 方式
- **Windows GBK 编码**: AI 返回含 emoji 的内容时，Python stdout/stderr 默认 GBK 编码导致 UnicodeEncodeError，已在 main.py 入口处 `sys.stdout.reconfigure(encoding="utf-8")`

### 10大考点
1. 数据信息知识 2. 数据采集编码 3. 人工智能 4. 信息社会
5. 信息系统组成 6. 物联网技术 7. 信息安全 8. 算法问题
9. Python基础 10. Python第三方库
