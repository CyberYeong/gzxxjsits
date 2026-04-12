"""
FastAPI 应用主入口
高中信息技术智能辅导系统 —— 后端服务
"""
import os
import sys
import time
from contextlib import asynccontextmanager

# Windows 环境下强制 UTF-8 输出，防止 AI 返回 emoji 时 GBK 编码报错
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from app.core.config import settings
from app.db.database import init_db, close_db, get_redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动
    logger.info(f"🚀 {settings.app_name} v{settings.app_version} 启动中...")
    
    try:
        await init_db()
        logger.info("✅ 数据库连接成功")
    except Exception as e:
        logger.warning(f"⚠️  数据库连接失败（继续启动）: {e}")
    
    try:
        redis = await get_redis()
        await redis.ping()
        logger.info("✅ Redis 连接成功")
    except Exception as e:
        logger.warning(f"⚠️  Redis 连接失败（继续启动）: {e}")
    
    logger.info("✅ 系统启动完成")

    # 加载智能体模型配置到内存
    try:
        from app.services.llm_factory import load_agent_configs
        await load_agent_configs()
        logger.info("✅ 智能体配置加载完成")
    except Exception as e:
        logger.warning(f"⚠️  智能体配置加载失败: {e}")

    yield
    
    # 关闭
    logger.info("🛑 系统关闭中...")
    await close_db()
    logger.info("✅ 系统已安全关闭")


# 创建应用
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
## 基于大语言模型的综合高中信息技术课程智能辅导系统

### 系统架构
- **调度智能体**：统一入口，智能路由
- **个性化学习智能体**：面向学生，学习路径规划、练习生成
- **教学辅助智能体**：面向教师，学情分析、作业管理
- **系统管理智能体**：面向管理员，用户权限、系统监控

### 技术栈
- LangChain/LangGraph 多智能体框架
- Ollama + Qwen3 本地大模型
- MySQL + ChromaDB + Redis 多模数据库
    """,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# CORS 跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求耗时中间件
@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    elapsed = round((time.time() - start) * 1000, 2)
    response.headers["X-Response-Time"] = f"{elapsed}ms"
    
    # 记录慢请求
    if elapsed > 3000:
        logger.warning(f"慢请求: {request.method} {request.url.path} - {elapsed}ms")
    
    return response


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    import traceback
    traceback.print_exc()
    logger.error(f"未捕获异常: {exc} - {request.url.path}")
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"},
    )


# 注册路由
from app.api.routes import auth, chat, learning, teaching, admin

app.include_router(auth.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(learning.router, prefix="/api")
app.include_router(teaching.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.get("/api/health", tags=["系统"])
async def health_check():
    """系统健康检查"""
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "agents": ["dispatch", "learning", "teaching", "system"],
    }


@app.get("/", tags=["系统"])
async def root():
    return {
        "message": f"欢迎使用 {settings.app_name}",
        "docs": "/api/docs",
        "version": settings.app_version,
    }
