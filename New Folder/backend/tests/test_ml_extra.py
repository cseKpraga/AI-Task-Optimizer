import pytest

# These tests require SQLAlchemy and pandas; skip if SQLAlchemy is not installed
pytest.importorskip("sqlalchemy", reason="sqlalchemy not available; skipping DB-related tests")
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Task, Base
from ml import fit_from_db_session, recommender, save_vectorizer, load_vectorizer


def test_fit_from_db(tmp_path):
    # create temporary sqlite file and session
    db_file = tmp_path / 'test.db'
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    s = SessionLocal()
    t1 = Task(title='Email client', description='Send status email', urgency=3)
    t2 = Task(title='Write docs', description='Document API endpoints', urgency=2)
    s.add_all([t1, t2])
    s.commit()

    # fit from this session
    ok = fit_from_db_session(s)
    assert ok is True
    assert len(recommender.documents) >= 2

    # persistence
    assert save_vectorizer(recommender) is True
    assert load_vectorizer() is True
