try:
    import pandas as pd
except Exception:
    pd = None

try:
    import numpy as np
except Exception:
    np = None

# Defer sklearn imports to runtime so module can be imported even when
# heavy ML libraries are not installed (allows testing of rule-based logic).
from datetime import datetime, timedelta
from pathlib import Path
import os
import pickle

# ============================================================================
# 1. TF-IDF RECOMMENDER
# ============================================================================

class TFIDFRecommender:
    def __init__(self):
        self.vectorizer = None
        self.tfidf_matrix = None
        self.documents = []
        self.task_ids = []
        self.task_titles = []
    
    def fit(self, documents):
        """Train on a list of task descriptions"""
        # Lazily import sklearn components to avoid hard dependency at import time
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
        except Exception:
            raise
        self.documents = documents
        self.vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
        self.tfidf_matrix = self.vectorizer.fit_transform(documents)

    def fit_with_ids(self, ids, titles, documents):
        """Train and keep mapping to task ids and titles"""
        self.task_ids = ids
        self.task_titles = titles
        self.fit(documents)
    
    def recommend(self, query, top_n=3):
        """Find similar tasks to the query"""
        if self.tfidf_matrix is None or len(self.documents) == 0:
            return []
        # Lazily import cosine_similarity
        from sklearn.metrics.pairwise import cosine_similarity

        query_vec = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, self.tfidf_matrix)[0]
        top_indices = np.argsort(similarities)[-top_n:][::-1]
        
        results = []
        for idx in top_indices:
            if similarities[idx] > 0:
                results.append({
                    'task': self.documents[idx],
                    'similarity_score': float(similarities[idx])
                })
        return results

# Initialize recommender with sample corpus
def load_sample_corpus():
    """Load sample tasks for TF-IDF training"""
    sample_file = Path(__file__).parent / "sample_data" / "tasks_sample.csv"
    try:
        if sample_file.exists():
            # Prefer pandas if available, otherwise use csv module
            if pd is not None:
                df = pd.read_csv(sample_file)
                return df['description'].tolist()
            else:
                import csv
                with open(sample_file, newline='', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    return [row.get('description', '') for row in reader]
    except:
        pass
    
    # Fallback corpus
    return [
        "Write project documentation and API reference",
        "Send email to stakeholders about project status",
        "Research new machine learning frameworks",
        "Design database schema for analytics",
        "Update README with installation instructions",
        "Fix critical bug in authentication module",
        "Perform server maintenance and backups",
        "Attend team meeting for sprint planning",
        "Create prototype for user interface",
        "Run unit tests and code coverage analysis"
    ]

recommender = TFIDFRecommender()
try:
    # Attempt to fit with sample corpus if sklearn is available
    recommender.fit(load_sample_corpus())
except Exception:
    # If sklearn or other ML libs are missing, leave recommender untrained
    pass

# Persistence helpers
VECT_FILE = Path(__file__).parent / 'model_vectorizer.pkl'

def save_vectorizer(recommender_obj):
    try:
        VECT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(VECT_FILE, 'wb') as f:
            pickle.dump({
                'vectorizer': recommender_obj.vectorizer,
                'documents': recommender_obj.documents,
                'task_ids': getattr(recommender_obj, 'task_ids', []),
                'task_titles': getattr(recommender_obj, 'task_titles', [])
            }, f)
        return True
    except Exception:
        return False

def load_vectorizer():
    if not VECT_FILE.exists():
        return False
    try:
        with open(VECT_FILE, 'rb') as f:
            data = pickle.load(f)
        recommender.vectorizer = data.get('vectorizer', recommender.vectorizer)
        recommender.documents = data.get('documents', recommender.documents)
        recommender.task_ids = data.get('task_ids', [])
        recommender.task_titles = data.get('task_titles', [])
        if recommender.documents:
            recommender.tfidf_matrix = recommender.vectorizer.transform(recommender.documents)
        return True
    except Exception:
        return False


def fit_from_db_session(db_session):
    """Load tasks from DB and fit the TF-IDF recommender. Expects SQLAlchemy session."""
    try:
        from models import Task
        rows = db_session.query(Task).filter(Task.description != None).all()
        ids = [r.id for r in rows]
        titles = [r.title for r in rows]
        docs = [r.description or r.title for r in rows]
        if docs:
            recommender.fit_with_ids(ids, titles, docs)
            save_vectorizer(recommender)
            return True
    except Exception:
        pass
    return False

# ============================================================================
# 2. RULE-BASED PRIORITY SCORER
# ============================================================================

def rule_based_priority(urgency, deadline_hours, estimated_time_hours, tags):
    """
    Calculate priority score based on multiple factors
    Score: 0-100
    
    Formula:
    - Urgency contribution: urgency * 20 (0-100)
    - Deadline urgency bonus: 0-30 if deadline < 24h
    - Time efficiency bonus: 0-10 for quick tasks
    """
    score = 0
    
    # Urgency (1-5 scale -> 20-100)
    urgency_score = (urgency / 5.0) * 100
    score += urgency_score * 0.5
    
    # Deadline bonus
    if deadline_hours is not None and deadline_hours < 24:
        deadline_bonus = (1 - deadline_hours / 24.0) * 30
        score += deadline_bonus
    
    # Time efficiency (prefer quick tasks)
    if estimated_time_hours <= 1.0:
        score += 10
    elif estimated_time_hours <= 2.0:
        score += 5
    
    # Tag-based boost
    if tags:
        if 'urgent' in tags.lower():
            score += 15
        if 'bug' in tags.lower():
            score += 10
        if 'meeting' in tags.lower():
            score -= 5
    
    return min(100, max(0, score))

# ============================================================================
# 3. OR-TOOLS SCHEDULER
# ============================================================================

def optimize_schedule(tasks, work_hours_per_day=8, days_horizon=7):
    """
    Use OR-Tools to create optimal task schedule
    Returns scheduled_start and scheduled_end for each task
    """
    from ortools.sat.python import cp_model
    
    if not tasks:
        return []
    
    model = cp_model.CpModel()
    
    # Variables: task start times (in hours from now)
    task_vars = {}
    for i, task in enumerate(tasks):
        max_time = days_horizon * 24
        task_vars[i] = model.NewIntVar(0, max_time, f'task_{i}_start')
    
    # Constraints: task durations and non-overlap
    intervals = {}
    for i, task in enumerate(tasks):
        duration = max(1, int(task.get('estimated_time_hours', 1)))
        intervals[i] = model.NewIntervalVar(
            task_vars[i],
            duration,
            task_vars[i] + duration,
            f'interval_{i}'
        )
    
    # Add no-overlap constraint (cumulative capacity = work_hours_per_day)
    model.AddCumulative(
        [intervals[i] for i in range(len(tasks))],
        [task.get('estimated_time_hours', 1) for task in tasks],
        work_hours_per_day,
        'daily_capacity'
    )
    
    # Objective: minimize total time
    model.Minimize(sum(task_vars.values()))
    
    # Solve
    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    
    result = []
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        now = datetime.now()
        for i, task in enumerate(tasks):
            start_hours = solver.Value(task_vars[i])
            duration = task.get('estimated_time_hours', 1)
            
            scheduled_start = now + timedelta(hours=start_hours)
            scheduled_end = scheduled_start + timedelta(hours=duration)
            
            result.append({
                'task_id': task.get('id'),
                'title': task.get('title'),
                'scheduled_start': scheduled_start.isoformat(),
                'scheduled_end': scheduled_end.isoformat()
            })
    
    return result

# ============================================================================
# 4. MOCK AI FUNCTION
# ============================================================================

def mock_AI_suggestions(task_title, task_description, tags=""):
    """
    Rule-based AI suggestions (no external API)
    Returns suggestions and potential subtasks
    """
    full_text = f"{task_title} {task_description} {tags}".lower()
    
    suggestions = []
    subtasks = []
    
    # Email detection
    if 'email' in full_text or 'send' in full_text or 'message' in full_text:
        suggestions.append("Consider scheduling this during business hours")
        suggestions.append("Prepare all necessary information before sending")
        subtasks.extend(["Draft email", "Review for clarity", "Send email"])
    
    # Research detection
    if 'research' in full_text or 'investigate' in full_text or 'explore' in full_text:
        suggestions.append("Set a time limit to avoid scope creep")
        suggestions.append("Document your findings")
        subtasks.extend(["Define research scope", "Gather resources", "Analyze findings", "Summarize results"])
    
    # Documentation detection
    if 'document' in full_text or 'readme' in full_text or 'wiki' in full_text:
        suggestions.append("Use clear formatting and examples")
        suggestions.append("Include code snippets if applicable")
        subtasks.extend(["Outline structure", "Write content", "Add examples", "Review & format"])
    
    # Bug/fixing detection
    if 'bug' in full_text or 'fix' in full_text or 'error' in full_text or 'debug' in full_text:
        suggestions.append("Reproduce the issue first")
        suggestions.append("Write a test case for the fix")
        subtasks.extend(["Reproduce bug", "Identify root cause", "Implement fix", "Test solution"])
    
    # Meeting detection
    if 'meeting' in full_text or 'standup' in full_text or 'review' in full_text:
        suggestions.append("Prepare agenda in advance")
        suggestions.append("Set clear time box")
        subtasks.extend(["Prepare materials", "Schedule meeting", "Attend meeting", "Document notes"])
    
    # Design detection
    if 'design' in full_text or 'schema' in full_text or 'architecture' in full_text:
        suggestions.append("Create visual diagrams")
        suggestions.append("Consider edge cases")
        subtasks.extend(["Sketch design", "Document requirements", "Get feedback", "Finalize design"])
    
    # Default suggestions if no matches
    if not suggestions:
        suggestions.append("Break this task into smaller steps")
        suggestions.append("Set clear acceptance criteria")
        subtasks.extend(["Plan approach", "Execute", "Review", "Complete"])
    
    return {
        'suggestions': suggestions[:3],  # Top 3
        'subtasks': subtasks[:5],  # Top 5
        'estimated_complexity': 'medium' if len(full_text) > 50 else 'low'
    }
