-- Initial database schema
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR NOT NULL,
    description TEXT,
    tags VARCHAR DEFAULT '',
    deadline DATETIME,
    urgency INTEGER DEFAULT 3,
    estimated_time_hours FLOAT DEFAULT 1.0,
    completed BOOLEAN DEFAULT 0,
    priority_score FLOAT DEFAULT 0.0,
    scheduled_start DATETIME,
    scheduled_end DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_priority ON tasks(priority_score);
CREATE INDEX IF NOT EXISTS idx_completed ON tasks(completed);
CREATE INDEX IF NOT EXISTS idx_created_at ON tasks(created_at);
