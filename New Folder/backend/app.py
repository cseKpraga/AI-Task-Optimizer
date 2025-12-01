from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import os
import secrets
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List

from database import engine, SessionLocal, Base, get_db
from models import Task
from schemas import TaskCreate, TaskOut
from ml import recommender, rule_based_priority, optimize_schedule, mock_AI_suggestions, fit_from_db_session, load_vectorizer

# Create tables
Base.metadata.create_all(bind=engine)

# Try to load persisted vectorizer if available
try:
    load_vectorizer()
except Exception:
    pass

# --------------------
# Admin auth (HTTP Basic)
# --------------------
security = HTTPBasic()

def get_admin(credentials: HTTPBasicCredentials = Depends(security)):
    """Validate HTTP Basic credentials against ADMIN_USER/ADMIN_PASSWORD env vars."""
    admin_user = os.getenv('ADMIN_USER', 'admin')
    admin_pass = os.getenv('ADMIN_PASSWORD', 'changeme')

    # constant-time comparison
    correct_user = secrets.compare_digest(credentials.username, admin_user)
    correct_pass = secrets.compare_digest(credentials.password, admin_pass)
    if not (correct_user and correct_pass):
        raise HTTPException(status_code=401, detail='Unauthorized')
    return credentials.username

# FastAPI app
app = FastAPI(
    title="AI Task Optimizer API",
    description="Full-stack task management with ML recommendations and scheduling"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# ============================================================================
# ENDPOINTS
# ============================================================================

@app.get("/")
def read_root():
    """Health check"""
    return {"message": "AI Task Optimizer API running", "version": "1.0"}

@app.post("/addTask")
def add_task(task: TaskCreate, db: Session = Depends(get_db)):
    """Add a new task with automatic priority scoring"""
    
    # Calculate deadline hours
    deadline_hours = None
    if task.deadline:
        deadline_hours = (task.deadline - datetime.now()).total_seconds() / 3600
    
    # Calculate priority score
    priority_score = rule_based_priority(
        urgency=task.urgency,
        deadline_hours=deadline_hours,
        estimated_time_hours=task.estimated_time_hours,
        tags=task.tags
    )
    
    # Create task
    db_task = Task(
        title=task.title,
        description=task.description,
        tags=task.tags,
        deadline=task.deadline,
        urgency=task.urgency,
        estimated_time_hours=task.estimated_time_hours,
        priority_score=priority_score
    )
    
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    # retrain recommender on DB content (persisted vectorizer will be updated)
    try:
        fit_from_db_session(db)
    except Exception:
        pass

    return TaskOut.from_orm(db_task)


@app.post('/updateSchedule')
def update_schedule(item: dict, db: Session = Depends(get_db), admin: str = Depends(get_admin)):
    """Update scheduled_start / scheduled_end for a task"""
    task_id = item.get('task_id')
    scheduled_start = item.get('scheduled_start')
    scheduled_end = item.get('scheduled_end')
    if not task_id:
        raise HTTPException(status_code=400, detail='task_id required')
    task = db.query(Task).filter(Task.id == int(task_id)).first()
    if not task:
        raise HTTPException(status_code=404, detail='task not found')
    try:
        if scheduled_start:
            task.scheduled_start = datetime.fromisoformat(scheduled_start)
        if scheduled_end:
            task.scheduled_end = datetime.fromisoformat(scheduled_end)
        db.commit()
        return {'status': 'ok', 'task_id': task.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/retrain')
def retrain_model(db: Session = Depends(get_db), admin: str = Depends(get_admin)):
    """Manually retrain TF-IDF recommender from current DB tasks and persist the vectorizer."""
    try:
        ok = fit_from_db_session(db)
        if ok:
            return {"status": "ok", "message": "Retrained vectorizer from DB"}
        else:
            raise HTTPException(status_code=500, detail='Retrain failed or no documents found')
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tasks", response_model=List[TaskOut])
def get_tasks(db: Session = Depends(get_db), completed: bool = False):
    """Get all tasks (filtered by completion status)"""
    query = db.query(Task).filter(Task.completed == completed)
    tasks = query.order_by(Task.priority_score.desc()).all()
    return tasks

@app.get("/recommend")
def get_recommendations(text: str, db: Session = Depends(get_db), top_n: int = 3):
    """Get TF-IDF recommendations and AI suggestions"""
    
    # TF-IDF recommendations
    tfidf_results = recommender.recommend(text, top_n=top_n)
    
    # Mock AI suggestions
    ai_data = mock_AI_suggestions(text, "", "")
    
    return {
        "query": text,
        "tfidf_recommendations": tfidf_results,
        "ai_suggestions": ai_data.get('suggestions', []),
        "suggested_subtasks": ai_data.get('subtasks', []),
        "complexity": ai_data.get('estimated_complexity', 'unknown')
    }

@app.post("/optimize")
def optimize_tasks(db: Session = Depends(get_db)):
    """Generate optimized schedule for pending tasks"""
    
    # Get active tasks
    tasks = db.query(Task).filter(Task.completed == False).all()
    
    if not tasks:
        return {"message": "No pending tasks", "schedule": []}
    
    # Convert to dict for scheduler
    task_dicts = [
        {
            'id': t.id,
            'title': t.title,
            'estimated_time_hours': t.estimated_time_hours,
            'priority_score': t.priority_score
        }
        for t in tasks
    ]
    
    # Optimize schedule
    schedule = optimize_schedule(task_dicts, work_hours_per_day=8, days_horizon=7)
    
    # Update database with scheduled times
    for scheduled_item in schedule:
        task = db.query(Task).filter(Task.id == scheduled_item['task_id']).first()
        if task:
            task.scheduled_start = datetime.fromisoformat(scheduled_item['scheduled_start'])
            task.scheduled_end = datetime.fromisoformat(scheduled_item['scheduled_end'])
    
    db.commit()
    
    return {
        "total_tasks": len(tasks),
        "scheduled_items": len(schedule),
        "schedule": schedule
    }

@app.get("/analytics")
def get_analytics(db: Session = Depends(get_db)):
    """Get productivity analytics"""
    
    all_tasks = db.query(Task).all()
    completed_tasks = db.query(Task).filter(Task.completed == True).all()
    
    # Priority distribution
    priority_counts = {
        'high': len([t for t in all_tasks if t.priority_score >= 75]),
        'medium': len([t for t in all_tasks if 50 <= t.priority_score < 75]),
        'low': len([t for t in all_tasks if t.priority_score < 50])
    }
    
    # Urgency distribution
    urgency_counts = {
        '1': len([t for t in all_tasks if t.urgency == 1]),
        '2': len([t for t in all_tasks if t.urgency == 2]),
        '3': len([t for t in all_tasks if t.urgency == 3]),
        '4': len([t for t in all_tasks if t.urgency == 4]),
        '5': len([t for t in all_tasks if t.urgency == 5])
    }
    
    # Timeline data (tasks created per day for last 7 days)
    timeline = {}
    for i in range(7):
        day = (datetime.now() - timedelta(days=i)).date()
        count = len([t for t in all_tasks if t.created_at.date() == day])
        timeline[str(day)] = count
    
    return {
        "total_tasks": len(all_tasks),
        "completed_tasks": len(completed_tasks),
        "completion_rate": len(completed_tasks) / max(1, len(all_tasks)),
        "average_priority_score": sum(t.priority_score for t in all_tasks) / max(1, len(all_tasks)),
        "priority_distribution": priority_counts,
        "urgency_distribution": urgency_counts,
        "creation_timeline": timeline
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
