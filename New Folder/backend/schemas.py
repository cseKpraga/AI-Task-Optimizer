from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    tags: Optional[str] = ""
    deadline: Optional[datetime] = None
    urgency: int = 3
    estimated_time_hours: float = 1.0

class TaskOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    tags: str
    deadline: Optional[datetime]
    urgency: int
    estimated_time_hours: float
    completed: bool
    priority_score: float
    scheduled_start: Optional[datetime]
    scheduled_end: Optional[datetime]
    created_at: datetime
    
    class Config:
        orm_mode = True
