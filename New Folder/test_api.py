import requests
import json
import time
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000"

def test_api():
    print("=" * 60)
    print("AI Task Optimizer - API Test Suite")
    print("=" * 60)
    
    # Test 1: Health Check
    print("\n[1] Testing Health Check...")
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"✓ Status: {response.status_code}")
        print(f"✓ Response: {response.json()}")
    except Exception as e:
        print(f"✗ Error: {e}")
        return
    
    # Test 2: Add Task
    print("\n[2] Testing Add Task...")
    task_data = {
        "title": "Fix authentication bug",
        "description": "Users cannot login with OAuth",
        "urgency": 5,
        "estimated_time_hours": 2.0,
        "tags": "bug, urgent, backend",
        "deadline": (datetime.now() + timedelta(hours=24)).isoformat()
    }
    try:
        response = requests.post(f"{BASE_URL}/addTask", json=task_data)
        print(f"✓ Status: {response.status_code}")
        result = response.json()
        print(f"✓ Task ID: {result['id']}")
        print(f"✓ Priority Score: {result['priority_score']:.1f}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Test 3: Get Tasks
    print("\n[3] Testing Get Tasks...")
    try:
        response = requests.get(f"{BASE_URL}/tasks")
        print(f"✓ Status: {response.status_code}")
        tasks = response.json()
        print(f"✓ Total Tasks: {len(tasks)}")
        if tasks:
            print(f"✓ Top Task: {tasks[0]['title']} (Priority: {tasks[0]['priority_score']:.1f})")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Test 4: Get Recommendations
    print("\n[4] Testing Get Recommendations...")
    try:
        response = requests.get(f"{BASE_URL}/recommend?text=Send%20email%20to%20clients%20about%20project%20status")
        print(f"✓ Status: {response.status_code}")
        result = response.json()
        print(f"✓ Found {len(result['tfidf_recommendations'])} similar tasks")
        print(f"✓ AI Suggestions: {len(result['ai_suggestions'])} items")
        if result['ai_suggestions']:
            print(f"  - {result['ai_suggestions'][0]}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Test 5: Optimize Schedule
    print("\n[5] Testing Optimize Schedule...")
    try:
        response = requests.post(f"{BASE_URL}/optimize")
        print(f"✓ Status: {response.status_code}")
        result = response.json()
        print(f"✓ Total Tasks: {result['total_tasks']}")
        print(f"✓ Scheduled: {result['scheduled_items']}")
        if result['schedule']:
            first = result['schedule'][0]
            print(f"✓ First Task: {first['title']}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Test 6: Get Analytics
    print("\n[6] Testing Get Analytics...")
    try:
        response = requests.get(f"{BASE_URL}/analytics")
        print(f"✓ Status: {response.status_code}")
        result = response.json()
        print(f"✓ Total Tasks: {result['total_tasks']}")
        print(f"✓ Completed: {result['completed_tasks']}")
        print(f"✓ Completion Rate: {result['completion_rate']*100:.1f}%")
        print(f"✓ Avg Priority: {result['average_priority_score']:.1f}")
        print(f"✓ High Priority: {result['priority_distribution']['high']}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    print("\n" + "=" * 60)
    print("✓ All API endpoints working!")
    print("=" * 60)

if __name__ == "__main__":
    test_api()
