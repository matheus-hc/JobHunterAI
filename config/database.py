from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from config.config import settings

# Criar o engine do SQLAlchemy com base na URL do PostgreSQL
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True  # Verifica a conexão antes de usar, ideal para conexões persistentes
)

# Fábrica de Sessões
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Sessão com escopo (thread-safe) para workers ou CLI
db_session = scoped_session(SessionLocal)

def get_db():
    """
    Gerador de dependência FastAPI que garante o fechamento correto da sessão após a requisição.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
