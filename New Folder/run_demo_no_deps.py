#!/usr/bin/env python3
"""
Lightweight demo runner that requires only the Python standard library.
It demonstrates: loading sample tasks, computing priority scores, simple keyword-based recommendations,
mock AI suggestions, and a greedy scheduler.

Run: `python run_demo_no_deps.py`

This is a fallback when heavy dependencies (scikit-learn, ortools) are not installed.
"""
from datetime import datetime, timedelta
import csv
import os
import json

# Load sample corpus from backend/sample_data/tasks_sample.csv if available
SAMPLE_CSV = os.path.join(os.path.dirname(__file__), 'backend', 'sample_data', 'tasks_sample.csv')

sample_tasks = []
if os.path.exists(SAMPLE_CSV):
    try:
        with open(SAMPLE_CSV, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=1):
                sample_tasks.append({
                    'id': i,
                    'title': row.get('title') or f'Task {i}',
                    'description': row.get('description') or row.get('title') or '',
                    'tags': row.get('tags') or '',
                    'urgency': int(row.get('urgency') or 3),
                    'estimated_time_hours': float(row.get('estimated_time_hours') or 1.0),
                    'deadline': None
                })
    except Exception:
        sample_tasks = []

# Fallback tasks
if not sample_tasks:
    sample_tasks = [
        {'id': 1, 'title': 'Write project documentation', 'description': 'Update README and API docs', 'tags': 'docs', 'urgency': 3, 'estimated_time_hours': 2.0, 'deadline': None},
        {'id': 2, 'title': 'Send status email', 'description': 'Email stakeholders with progress update', 'tags': 'email', 'urgency': 4, 'estimated_time_hours': 0.5, 'deadline': None},
        {'id': 3, 'title': 'Research ML models', 'description': 'Investigate scikit-learn and newer frameworks', 'tags': 'research', 'urgency': 2, 'estimated_time_hours': 3.0, 'deadline': None},
        {'id': 4, 'title': 'Fix login bug', 'description': 'Resolve authentication error on mobile', 'tags': 'bug', 'urgency': 5, 'estimated_time_hours': 1.5, 'deadline': None},
        {'id': 5, 'title': 'Prepare meeting agenda', 'description': 'Create agenda for sprint planning', 'tags': 'meeting', 'urgency': 3, 'estimated_time_hours': 0.75, 'deadline': None}
    ]

# ---------- rule-based priority (copied/simplified from ml.py) ----------

def rule_based_priority(urgency, deadline_hours, estimated_time_hours, tags):
    score = 0
    urgency_score = (urgency / 5.0) * 100
    score += urgency_score * 0.5

    if deadline_hours is not None and deadline_hours < 24:
        deadline_bonus = (1 - deadline_hours / 24.0) * 30
        score += deadline_bonus

    if estimated_time_hours <= 1.0:
        score += 10
    elif estimated_time_hours <= 2.0:
        score += 5

    if tags:
        if 'urgent' in tags.lower():
            score += 15
        if 'bug' in tags.lower():
            score += 10
        if 'meeting' in tags.lower():
            score -= 5

    return min(100, max(0, score))

# ---------- simple keyword-based recommender ----------

def simple_recommend(query, tasks, top_n=3):
    q_words = set([w.strip('.,').lower() for w in query.split() if w])
    scored = []
    for t in tasks:
        text = (t.get('title','') + ' ' + t.get('description','')).lower()
        words = set([w.strip('.,') for w in text.split() if w])
        overlap = len(q_words & words)
        scored.append((overlap, t))
    scored.sort(key=lambda x: x[0], reverse=True)
    results = [s[1] for s in scored if s[0] > 0][:top_n]
    return results

# ---------- mock AI suggestions (copied/simplified) ----------

def mock_AI_suggestions(task_title, task_description, tags=""):
    full_text = f"{task_title} {task_description} {tags}".lower()
    suggestions = []
    subtasks = []
    if 'email' in full_text or 'send' in full_text or 'message' in full_text:
        suggestions.append("Consider scheduling this during business hours")
        suggestions.append("Prepare all necessary information before sending")
        subtasks.extend(["Draft email", "Review for clarity", "Send email"])    
    if 'research' in full_text or 'investigate' in full_text:
        suggestions.append("Set a time limit to avoid scope creep")
        subtasks.extend(["Define research scope", "Gather resources", "Analyze findings"])    
    if 'document' in full_text or 'readme' in full_text:
        suggestions.append("Use clear formatting and examples")
        subtasks.extend(["Outline structure", "Write content"])    
    if 'bug' in full_text or 'fix' in full_text:
        suggestions.append("Reproduce the issue first")
        subtasks.extend(["Reproduce bug", "Identify root cause", "Implement fix"])    
    if 'meeting' in full_text:
        suggestions.append("Prepare agenda in advance")
        subtasks.extend(["Prepare materials", "Schedule meeting"])    
    if not suggestions:
        suggestions.append("Break this task into smaller steps")
        subtasks.extend(["Plan approach", "Execute"])    
    return {'suggestions': suggestions[:3], 'subtasks': subtasks[:5], 'estimated_complexity': 'medium' if len(full_text) > 50 else 'low'}

# ---------- simple greedy scheduler ----------

def greedy_schedule(tasks, work_hours_per_day=8, start_date=None):
    if start_date is None:
        start = datetime.now()
    else:
        start = start_date
    # Align to next hour
    if start.minute or start.second or start.microsecond:
        start = start.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)

    schedule = []
    current = start
    hours_today_left = work_hours_per_day

    for t in sorted(tasks, key=lambda x: x.get('priority_score', 0), reverse=True):
        duration = max(1, int(round(t.get('estimated_time_hours', 1))))
        # if doesn't fit today, move to next day
        if duration > hours_today_left:
            # move to next day at same hour
            current = (current + timedelta(days=1)).replace(hour=current.hour)
            hours_today_left = work_hours_per_day
        scheduled_start = current
        scheduled_end = scheduled_start + timedelta(hours=duration)
        schedule.append({
            'task_id': t['id'],
            'title': t['title'],
            'scheduled_start': scheduled_start.isoformat(),
            'scheduled_end': scheduled_end.isoformat()
        })
        current = scheduled_end
        hours_today_left -= duration
        if hours_today_left <= 0:
            current = (current + timedelta(days=1)).replace(hour=current.hour)
            hours_today_left = work_hours_per_day

    return schedule

# ---------- Demo run ----------

def main():
    # Compute priority for tasks
    for t in sample_tasks:
        t['priority_score'] = rule_based_priority(t.get('urgency',3), None, t.get('estimated_time_hours',1.0), t.get('tags',''))

    print('\n=== Tasks (with computed priority) ===')
    for t in sample_tasks:
        print(f"[{t['id']}] {t['title']} (priority={t['priority_score']:.1f}, est={t['estimated_time_hours']}h)")

    # Recommendation example
    query = 'send project status email'
    recs = simple_recommend(query, sample_tasks, top_n=3)
    print('\n=== Recommendations for query:', query, '===')
    for r in recs:
        print(f"- {r['title']} (id={r['id']}) - {r['description']}")

    # AI suggestions example
    print('\n=== AI suggestions for "Fix login bug" ===')
    ai = mock_AI_suggestions('Fix login bug', 'Resolve authentication error on mobile', 'bug')
    print('Suggestions:', ai['suggestions'])
    print('Suggested subtasks:', ai['subtasks'])

    # Schedule
    schedule = greedy_schedule(sample_tasks, work_hours_per_day=8)
    print('\n=== Greedy schedule for next days ===')
    for s in schedule:
        print(f"Task {s['task_id']} -> {s['scheduled_start']} to {s['scheduled_end']}")

    # Write outputs to demo_output.json
    out = {'tasks': sample_tasks, 'recommendations': [r['id'] for r in recs], 'ai': ai, 'schedule': schedule}
    with open('demo_output.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2)
    print('\nWrote demo_output.json')

if __name__ == '__main__':
    main()
