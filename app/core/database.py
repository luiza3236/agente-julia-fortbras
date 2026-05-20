"""
database.py — Configuração da conexão com o banco de dados SQLite.

SQLAlchemy é o ORM (Object-Relational Mapper) usado.
ORM = você escreve classes Python, ele traduz para SQL automaticamente.

Em produção, troque a DATABASE_URL para PostgreSQL:
  postgresql+asyncpg://user:password@host/dbname
"""

import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker

# Garante que a pasta data/ existe
os.makedirs("./data", exist_ok=True)

# Arquivo SQLite gerado em data/agente.db
DATABASE_URL = "sqlite+aiosqlite:///./data/agente.db"

# Engine: a conexão com o banco de dados
# echo=False em produção; use echo=True para ver o SQL gerado (debug)
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
)

# Fábrica de sessões: cada requisição recebe sua própria sessão
AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Classe base para todos os modelos (tabelas)
Base = declarative_base()


async def get_db():
    """
    Dependency injection do FastAPI.
    Garante que a sessão é fechada corretamente após cada requisição.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
