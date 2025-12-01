import pytest
import subprocess
import sqlite3
import os
import time
import json

# These integration tests rely on the full stack (FastAPI + SQLAlchemy).
# Skip the entire module if SQLAlchemy or FastAPI are not available or compatible.
pytest.importorskip("sqlalchemy", reason="sqlalchemy not available; skipping integration tests")
pytest.importorskip("fastapi", reason="FastAPI not available or incompatible; skipping integration tests")

from fastapi.testclient import TestClient

# Use an in-memory SQLite database for tests to avoid touching disk
os.environ['DATABASE_URL'] = "sqlite:///:memory:"

# Ensure we can import the app AFTER setting DATABASE_URL
from app import app


def setup_module(module):
    """Run DB init before tests (creates data/tasks.db)"""
    # run the init_db script to create DB and tables
    subprocess.run(["python", "scripts/init_db.py"], check=True)
    # small sleep to ensure filesystem flush
    time.sleep(0.5)


def test_add_task_and_get_tasks():
    client = TestClient(app)

    payload = {
        "title": "Test Task from pytest",
        "description": "This is a task created during tests",
        "tags": "test,automation",
        "urgency": 4,
        "estimated_time_hours": 1.5,
        "deadline": None
    }

    resp = client.post('/addTask', json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data['title'] == payload['title']
    assert 'priority_score' in data

    # Fetch tasks
    resp2 = client.get('/tasks')
    assert resp2.status_code == 200
    tasks = resp2.json()
    assert any(t['title'] == payload['title'] for t in tasks)


def test_recommend_endpoint():
    client = TestClient(app)
    resp = client.get('/recommend', params={'text': 'send email to client', 'top_n': 2})
    assert resp.status_code == 200
    data = resp.json()
    assert 'tfidf_recommendations' in data and 'ai_suggestions' in data


def test_optimize_endpoint():
    client = TestClient(app)
    # Optimize existing tasks (may be none) - ensure endpoint responds
    resp = client.post('/optimize', json={})
    assert resp.status_code == 200
    data = resp.json()
    assert 'schedule' in data


def test_update_schedule_endpoint():
    client = TestClient(app)
    # create a task
    payload = {
        "title": "Sched Task",
        "description": "To be scheduled",
        "tags": "",
        "urgency": 3,
        "estimated_time_hours": 1.0,
        "deadline": None
    }
    r = client.post('/addTask', json=payload)
    assert r.status_code == 200
    task = r.json()

    # update schedule
    start = (datetime.now() + timedelta(hours=1)).isoformat()
    end = (datetime.now() + timedelta(hours=2)).isoformat()
    resp = client.post('/updateSchedule', json={'task_id': task['id'], 'scheduled_start': start, 'scheduled_end': end})
    assert resp.status_code == 200
    out = resp.json()
    assert out.get('status') == 'ok'
