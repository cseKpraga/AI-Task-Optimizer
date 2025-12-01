from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from sqlalchemy.sql import func
from database import Base

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(Text)
    tags = Column(String, default="")
    deadline = Column(DateTime, nullable=True)
    urgency = Column(Integer, default=3)  # 1-5 scale
    estimated_time_hours = Column(Float, default=1.0)
    completed = Column(Boolean, default=False)
    priority_score = Column(Float, default=0.0)
    scheduled_start = Column(DateTime, nullable=True)
    scheduled_end = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
