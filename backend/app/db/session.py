from app.core.config import settings
from sqlalchemy import create_engine


engine = create_engine(settings.database_url, pool_pre_ping=True)
direct_engine = create_engine(settings.direct_url, pool_pre_ping=True)
reader_engine = create_engine(settings.llm_reader_url, pool_pre_ping=True)


