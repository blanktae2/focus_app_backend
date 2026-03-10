from fastapi import FastAPI
from database import get_db_connection
from datetime import date, timedelta

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Backend is running"}

@app.post("/register")
def register_user(name: str, email: str, password: str):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)"
        values = (name, email, password)

        cursor.execute(query, values)
        conn.commit()

        cursor.close()
        conn.close()

        return {"message": "User registered successfully"}

    except Exception as e:
        return {"error": str(e)}
    
@app.post("/login")
def login_user(email: str, password: str):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM users WHERE email = %s AND password = %s"
        values = (email, password)

        cursor.execute(query, values)
        user = cursor.fetchone()
        if user:
            return {"message": "Login successful", "user_id": user[0], "name": user[1]}
        else:
            return {"message": "Invalid email or password"}

    except Exception as e:
        return {"error": str(e)}
        conn = get_db_connection()
        # dictionary=True helps us return a clean list of tasks
        cursor = conn.cursor(dictionary=True)

        # SQL to fetch all tasks belonging to this user
        query = "SELECT id, title, description, status FROM tasks WHERE user_id = %s"
        cursor.execute(query, (user_id,))
        tasks = cursor.fetchall()

        cursor.close()
        conn.close()
@app.get("/dashboard/{user_id}")
def get_dashboard_summary(user_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True, buffered=True)

        # 1. Fetch Profile Details
        cursor.execute("SELECT name, email FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        if not user:
            return {"error": "User not found"}

        # 2. Fetch Streak (This defines the 'streak' variable)
        cursor.execute("SELECT current_streak FROM streaks WHERE user_id = %s", (user_id,))
        streak_data = cursor.fetchone()
        streak = streak_data['current_streak'] if streak_data else 0

        # 3. Fetch Focus Data (This defines 'focus_data')
        cursor.execute("SELECT COUNT(*) as sessions, SUM(duration) as total_min FROM focus_sessions WHERE user_id = %s", (user_id,))
        focus_data = cursor.fetchone()

        cursor.close()
        conn.close()

        # 5. Return the full summary (Added missing commas here!)
        return {
            "name": user['name'],
            "email": user['email'],
            "stats": {
                "current_streak": streak,
                "total_sessions": focus_data['sessions'] or 0,
                "total_hours": round((focus_data['total_min'] or 0) / 60, 1)
            },
            "message": "Dashboard Summary Loaded"
        }
    except Exception as e:
        return {"error": str(e)}
@app.get("/tasks/{user_id}")
def get_user_tasks(user_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True) # Using dictionary=True makes results easier to return
        
        query = "SELECT * FROM tasks WHERE user_id = %s"
        cursor.execute(query, (user_id,))
        tasks = cursor.fetchall() # This defines the 'tasks' variable
        
        cursor.close()
        conn.close()
        
        return {"user_id": user_id, "tasks": tasks}
    except Exception as e:
        return {"error": str(e)}
# 1. ADD TASK API: Saves a new task for a specific user
@app.post("/tasks")
def add_task(user_id: int, title: str, description: str = None):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "INSERT INTO tasks (user_id, title, description) VALUES (%s, %s, %s)"
        cursor.execute(query, (user_id, title, description))
        conn.commit()
        cursor.close()
        conn.close()
        return {"status": "success", "message": "Task added successfully!"}
    except Exception as e:
        return {"error": str(e)}

 #5. FOCUS SESSION SYSTEM

# A. Start a Session
@app.post("/focus/start")
def start_focus(user_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "INSERT INTO focus_sessions (user_id) VALUES (%s)"
        cursor.execute(query, (user_id,))
        conn.commit()
        session_id = cursor.lastrowid # Gets the ID of the session just started
        cursor.close()
        conn.close()
        return {"message": "Focus session started!", "session_id": session_id}
    except Exception as e:
        return {"error": str(e)}

# B. End a Session (Calculates total minutes)
@app.post("/focus/end")
def end_focus(session_id: int, user_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # 1. Update the session end time and duration
        cursor.execute("""
            UPDATE focus_sessions 
            SET end_time = CURRENT_TIMESTAMP, 
            duration = TIMESTAMPDIFF(MINUTE, start_time, CURRENT_TIMESTAMP)
            WHERE id = %s
        """, (session_id,))
        
        # 2. Update the Streak Logic
        today = date.today()
        yesterday = today - timedelta(days=1)
        
        cursor.execute("SELECT * FROM streaks WHERE user_id = %s", (user_id,))
        streak = cursor.fetchone()
        
        if not streak:
            # First time user: Create their first streak record
            cursor.execute("""
                INSERT INTO streaks (user_id, current_streak, longest_streak, last_active_date) 
                VALUES (%s, 1, 1, %s)
            """, (user_id, today))
        else:
            last_date = streak['last_active_date']
            curr_streak = streak['current_streak']
            
            if last_date == yesterday:
                # User focused yesterday: Increase the streak
                new_streak = curr_streak + 1
                new_longest = max(new_streak, streak['longest_streak'])
                cursor.execute("""
                    UPDATE streaks SET current_streak = %s, longest_streak = %s, last_active_date = %s 
                    WHERE user_id = %s
                """, (new_streak, new_longest, today, user_id))
            elif last_date < yesterday:
                # User missed a day: Reset streak to 1
                cursor.execute("""
                    UPDATE streaks SET current_streak = 1, last_active_date = %s 
                    WHERE user_id = %s
                """, (today, user_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        return {"message": "Session ended and streak updated!"}
    except Exception as e:
        return {"error": str(e)}
# C. Get Session History
@app.get("/focus/{user_id}")
def get_focus_history(user_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        query = "SELECT * FROM focus_sessions WHERE user_id = %s"
        cursor.execute(query, (user_id,))
        history = cursor.fetchall()
        cursor.close()
        conn.close()
        return {"user_id": user_id, "sessions": history}
    except Exception as e:
        return {"error": str(e)}
@app.get("/streak/{user_id}")
def get_user_streak(user_id: int):
    try:
        conn = get_db_connection()
        # buffered=True prevents the "Unread result" error
        cursor = conn.cursor(dictionary=True, buffered=True)
        
        query = "SELECT current_streak, longest_streak FROM streaks WHERE user_id = %s"
        cursor.execute(query, (user_id,))
        streak_result = cursor.fetchone()
        
        cursor.close()
        conn.close()

        if streak_result:
            return {
                "user_id": user_id,
                "current_streak": streak_result['current_streak'],
                "longest_streak": streak_result['longest_streak']
            }
        else:
            return {
                "user_id": user_id, 
                "current_streak": 0, 
                "longest_streak": 0
            }
    except Exception as e:
        return {"error": str(e)}
