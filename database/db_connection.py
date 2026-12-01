import sqlite3
from pathlib import Path

DB_Path = Path(__file__).resolve().with_name("task.db")

def create_connection():
    try:
        connection = sqlite3.connect(DB_Path)
        connection.row_factory = sqlite3.Row
        return connection
    except sqlite3.Error as e:
        print("Database connection error:", e)
        return None

def create_task_table():
    connection = create_connection()
    
    if connection is None:
        return False
    
    
    try: 
        cursor = connection.cursor()
        
        cursor.execute("""
                    CREATE TABLE IF NOT EXISTS tasks(
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        description TEXT,
                        due_date TEXT
                    )
                """)
        cursor.execute("PRAGMA table_info(tasks)")
        
        columns = [column["name"] for column in cursor.fetchall()]
        
        if "status" not in columns:
            cursor.execute("""
                ALTER TABLE tasks
                ADD COLUMN status TEXT NOT NULL DEFAULT "Pending"           
                """)
        
        connection.commit()
        return True
    
    except sqlite3.Error as e:
        print("Database error:", e)
        connection.rollback()
        return False
    
    finally:
        connection.close()
    
if __name__ == "__main__":
    create_task_table()
    print("Database initialized!")