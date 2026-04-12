"""
数据库连接管理
"""
import redis.asyncio as aioredis
from loguru import logger
from tortoise import Tortoise

from app.core.config import settings

# Redis 全局连接池
_redis_pool: aioredis.Redis | None = None


async def init_db() -> None:
    """初始化 Tortoise ORM"""
    await Tortoise.init(config=settings.tortoise_config)
    await Tortoise.generate_schemas(safe=True)
    logger.info("数据库初始化完成")


async def close_db() -> None:
    await Tortoise.close_connections()
    logger.info("数据库连接已关闭")


async def get_redis() -> aioredis.Redis:
    """获取 Redis 连接"""
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=20,
        )
    return _redis_pool


async def close_redis() -> None:
    global _redis_pool
    if _redis_pool:
        await _redis_pool.aclose()
        _redis_pool = None
        logger.info("Redis 连接已关闭")
