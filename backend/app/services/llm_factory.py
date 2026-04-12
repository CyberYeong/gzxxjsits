"""
LLM 工厂：统一创建/复用 Ollama 连接，支持 agent 级别模型配置
"""
from functools import lru_cache
from langchain_ollama import ChatOllama, OllamaEmbeddings
from app.core.config import settings


# 缓存实例引用，方便清除
_llm_cache: dict = {}
_embed_instance = None

# 内存中的 agent 模型配置缓存
_agent_model_map: dict = {}


async def load_agent_configs():
    """启动时从数据库加载所有 agent 配置到内存"""
    try:
        from app.models.system import AgentConfig
        configs = await AgentConfig.all()
        for c in configs:
            _agent_model_map[c.agent_name] = {
                "model_name": c.model_name,
                "temperature": c.temperature,
                "max_tokens": c.max_tokens,
                "is_enabled": c.is_enabled,
            }
    except Exception:
        pass  # 数据库未就绪时不阻塞启动


def get_agent_config(agent_name: str) -> dict:
    """获取 agent 配置，返回 model_name, temperature, max_tokens"""
    return _agent_model_map.get(agent_name, {})


def get_llm(
    model_name: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> ChatOllama:
    """获取 ChatOllama 实例（按 model+temperature+max_tokens 缓存）"""
    key = (model_name or settings.ollama_model, temperature or settings.llm_temperature, max_tokens or settings.llm_max_tokens)
    if key not in _llm_cache:
        _llm_cache[key] = ChatOllama(
            model=key[0],
            base_url=settings.ollama_base_url,
            temperature=key[1],
            num_predict=key[2],
            timeout=settings.llm_timeout,
        )
    return _llm_cache[key]


def get_agent_llm(agent_name: str) -> ChatOllama:
    """根据 agent 配置获取对应的 LLM 实例"""
    config = get_agent_config(agent_name)
    model_name = config.get("model_name") or settings.ollama_model
    temperature = config.get("temperature", settings.llm_temperature)
    max_tokens = config.get("max_tokens", settings.llm_max_tokens)
    return get_llm(model_name=model_name, temperature=temperature, max_tokens=max_tokens)


def get_embeddings() -> OllamaEmbeddings:
    """获取嵌入模型实例"""
    global _embed_instance
    if _embed_instance is None:
        _embed_instance = OllamaEmbeddings(
            model=settings.ollama_embed_model,
            base_url=settings.ollama_base_url,
        )
    return _embed_instance


def clear_llm_cache():
    """清除 LLM 缓存，使新配置生效"""
    global _llm_cache
    _llm_cache = {}


def clear_embed_cache():
    """清除嵌入模型缓存"""
    global _embed_instance
    _embed_instance = None


def update_agent_model(agent_name: str, model_name: str, temperature: float, max_tokens: int):
    """更新内存中的 agent 模型配置（管理员保存配置时调用）"""
    _agent_model_map[agent_name] = {
        "model_name": model_name,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
