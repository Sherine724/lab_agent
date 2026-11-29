import asyncio
import logging
from app.database import SessionLocal
from app.services import rag_service
from app.config import settings

logger=logging.getLogger(__name__)

def _warm_up_once():
    """同步预热一次：后台任务没有请求上下文，不能用Depends(get_db)，
    自己从会话工厂开一个session，用完必须关闭，否则连接会泄漏。
    调用get_index复用懒加载的双重检查锁，不另写建索引逻辑"""
    db=SessionLocal()
    try:
        rag_service.get_index(db)
    finally:
        db.close()

async def rag_warmup():
    """一次性启动预热协程：应用启动后在后台加载embedding模型、建好向量索引，
    让首个提问的用户不必在请求路径上等模型加载（本地加载要几秒，
    首次从HF镜像下载要几分钟）。由main.py的lifespan在启动时create_task拉起。
    加载模型是同步重活（磁盘IO+CPU），放进asyncio.to_thread到线程池执行，
    避免阻塞事件循环（FastAPI的请求处理也跑在这个循环上）。
    失败只记日志不重试：get_index里_index仍为None，
    下次用户提问走懒加载路径就等于自动重试了一次"""
    if not settings.RAG_WARMUP_ON_STARTUP:
        logger.info("RAG启动预热已关闭（RAG_WARMUP_ON_STARTUP=false），退回首次提问时懒加载")
        return
    logger.info("RAG向量索引预热开始")
    try:
        await asyncio.to_thread(_warm_up_once)
    except Exception:
        logger.exception("RAG向量索引预热失败，将在用户首次提问时重试")
    else:
        logger.info("RAG向量索引预热完成，状态：%s",rag_service.get_status()["status"])
