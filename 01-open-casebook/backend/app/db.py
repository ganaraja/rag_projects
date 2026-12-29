from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from .config import settings

_engine: AsyncEngine | None = None


def get_engine() -> AsyncEngine | None:
    global _engine
    if _engine is not None:
        return _engine
    try:
        _engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    except Exception:
        _engine = None
    return _engine
