import asyncio
import logging
from app.database import SessionLocal
from app.services import reservation_service
from app.config import settings

logger=logging.getLogger(__name__)

def _scan_once()->int:
    """同步扫描一次：后台任务没有请求上下文，不能用Depends(get_db)，
    自己从会话工厂开一个session，用完必须关闭，否则连接会泄漏"""
    db=SessionLocal()
    try:
        return reservation_service.auto_cancel_expired(db)
    finally:
        db.close()

async def expired_reservation_scanner():
    """常驻后台协程：定期扫描过期的待审核预约并自动取消、释放名额。
    由main.py的lifespan在应用启动时create_task拉起，关闭时cancel。
    扫描是同步数据库操作，放进asyncio.to_thread到线程池执行，
    避免查询期间阻塞事件循环（FastAPI的请求处理也跑在这个循环上）"""
    interval=settings.RESERVATION_SCAN_INTERVAL_SECONDS
    logger.info("过期待审核预约扫描任务已启动，间隔%s秒",interval)
    while True:
        try:
            count=await asyncio.to_thread(_scan_once)
            if count>0:
                logger.info("已自动取消%s条过期的待审核预约",count)
        except Exception:
            #扫描失败不能让后台任务崩掉退出，记日志等下一轮重试
            logger.exception("扫描过期待审核预约失败")
        await asyncio.sleep(interval)
