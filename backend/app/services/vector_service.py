"""
向量库服务（降级版） —— ChromaDB 不可用时返回空结果
"""
from typing import Any
from loguru import logger


class VectorStoreService:
    """ChromaDB 向量存储服务（带降级保护）"""

    _available: bool = False

    @classmethod
    async def _init(cls):
        """尝试初始化 ChromaDB，失败时标记不可用"""
        try:
            import chromadb
            from app.core.config import settings
            client = chromadb.HttpClient(
                host=settings.chroma_host,
                port=settings.chroma_port,
            )
            client.heartbeat()
            cls._available = True
            logger.info(f"ChromaDB 向量库连接成功: {settings.chroma_host}:{settings.chroma_port}")
        except Exception as e:
            cls._available = False
            logger.warning(f"ChromaDB 不可用（将跳过向量检索）: {e}")

    @classmethod
    async def search_knowledge(
        cls, query: str, chapter: int | None = None, k: int = 5
    ) -> list[dict[str, Any]]:
        """知识点语义检索（ChromaDB不可用时返回空列表）"""
        if not cls._available:
            return []
        try:
            import chromadb
            from app.core.config import settings
            from app.services.llm_factory import get_embeddings

            client = chromadb.HttpClient(
                host=settings.chroma_host,
                port=settings.chroma_port,
            )
            collection = client.get_or_create_collection(settings.chroma_collection)
            embeddings = get_embeddings()
            query_embedding = embeddings.embed_query(query)

            where = {"chapter": chapter} if chapter else None
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=k,
                where=where,
            )
            docs = []
            for i, doc in enumerate(results.get("documents", [[]])[0]):
                metadata = (results.get("metadatas", [[]])[0][i] if results.get("metadatas") else {})
                docs.append({
                    "content": doc,
                    "metadata": metadata,
                    "score": float(results.get("distances", [[1.0]])[0][i]),
                })
            return docs
        except Exception as e:
            logger.error(f"向量检索失败: {e}")
            return []

    @classmethod
    async def add_knowledge_point(
        cls,
        kp_id: int,
        kp_code: str,
        kp_name: str,
        content: str,
        chapter: int,
        difficulty: int,
    ) -> str:
        """向向量库添加知识点（ChromaDB不可用时跳过）"""
        if not cls._available:
            return f"kp_{kp_id}"
        try:
            import chromadb
            from app.core.config import settings
            from app.services.llm_factory import get_embeddings

            client = chromadb.HttpClient(
                host=settings.chroma_host,
                port=settings.chroma_port,
            )
            collection = client.get_or_create_collection(settings.chroma_collection)
            embeddings = get_embeddings()
            text = f"{kp_name}\n\n{content}"
            vector = embeddings.embed_query(text)
            vector_id = f"kp_{kp_id}"
            collection.upsert(
                ids=[vector_id],
                embeddings=[vector],
                documents=[text],
                metadatas=[{
                    "kp_id": kp_id,
                    "kp_code": kp_code,
                    "kp_name": kp_name,
                    "chapter": chapter,
                    "difficulty": difficulty,
                }],
            )
            return vector_id
        except Exception as e:
            logger.error(f"向量库写入失败: {e}")
            return f"kp_{kp_id}"


vector_service = VectorStoreService()
