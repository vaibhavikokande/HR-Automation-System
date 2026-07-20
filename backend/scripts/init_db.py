"""Dev convenience: create all tables directly from SQLAlchemy models.

For production use Alembic migrations instead (`alembic upgrade head`).
"""
from app.db.base import Base
from app.db.models import *  # noqa: F401,F403 - registers all models on Base.metadata
from app.db.session import engine

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Database tables created.")
