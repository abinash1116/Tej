from time import strptime
from database.db_connection import create_connection
from datetime import datetime
from zoneinfo import ZoneInfo
import nepali_datetime
import sqlite3


def normalize_due_date(value):
    separator = "/" if "/" in value else "-"
    date_parts = value.split(separator)
    if (
        len(date_parts) != 3
        or len(date_parts[0]) != 4
        or len(date_parts[1]) != 2
        or len(date_parts[2]) != 2
        or not all(part.isdecimal() for part in date_parts)
    ):
        raise ValueError("Enter a date in YYYY/MM/DD or YYYY-MM-DD format.")

    year, month, day = (int(part) for part in date_parts)
    if year < 1 or not 1 <= month <= 12:
        raise ValueError("Year or month is outside the valid range.")

    if separator == "/":
        if not 1 <= day <= 32:
            raise ValueError("Nepali BS day must be between 1 and 32.")
    else:
        try:
            parsed_date = strptime(value, "%Y-%m-%d")
        except ValueError as error:
            raise ValueError("Enter a valid Gregorian AD date.") from error
        year, month, day = (
            parsed_date.tm_year,
            parsed_date.tm_mon,
            parsed_date.tm_mday,
        )

    return f"{year:04d}{separator}{month:02d}{separator}{day:02d}"


def get_task_by_id(tasks, task_id):
    for task in tasks:
        if task.get("id") == task_id:
            return task
    return None


def select_matching_task(matches, action):
    if len(matches) == 1:
        return matches[0]

    print("Multiple matching tasks found:")
    for task in matches:
        print(f"ID: {task.get('id', 'not assigned')} - {task['name']}")

    task_id = input(f"Enter the task ID to {action}: ").strip()
    try:
        selected_task_id = int(task_id)
    except ValueError:
        print("Invalid task ID. Enter a number.")
        return None

    selected_task = get_task_by_id(matches, selected_task_id)
    if selected_task is None:
        print("No matching task ID found.")
    return selected_task


def confirm_task_action(answer):
    return answer.strip().casefold() in ("yes", "y")

def remove_task(tasks, task):
    if task not in  tasks:
        print("Task not found in the list.")
        return False
    tasks.remove(task)
    return True

def update_task(tasks, task, field, new_values):
    if task not in tasks:
        return False
    task.update({field: new_values})
    return True

def assign_task_ids(tasks):
    used_ids = set()
    next_id = 1
    for task in tasks:
        task_id = task.get("id")
        if (
            isinstance(task_id, int)
            and not isinstance(task_id, bool)
            and task_id > 0
            and task_id not in used_ids
        ):
            used_ids.add(task_id)
            continue

        while next_id in used_ids:
            next_id += 1
        task["id"] = next_id
        used_ids.add(next_id)
        next_id += 1

def add_task_from_assistant(name, description = None, due_date= None):
    if not name or not name.strip():
        print("Task name cannot be empty. Please provide a valid task name.")
        return
    
    name = name.strip()
    
    if description is not None:
        description = description.strip() or None
    
    if due_date is not None:
        due_date = due_date.strip() or None
        
    if due_date is not None:
        due_date = normalize_due_date(due_date)
    
    connection = create_connection()
    
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
                INSERT INTO tasks(name, description, due_date) VALUES(?, ?, ?)
                                
            """,
            (name, description, due_date))
        
        task_id = cursor.lastrowid
        connection.commit()
        
        return{
            "id": task_id,
            "name": name,
            "description": description,
            "due_date": due_date
        }
        
    except sqlite3.Error as e:
        print("Database error:", e)
        connection.rollback()
        return None
    
    finally:
        connection.close()

def view_task_from_assistant(status=None):
    """
    Retrieve all tasks or filter tasks by status.
    """

    update_overdue_tasks()
    
    connection = create_connection()
    

    if connection is None:
        return []

    try:
        cursor = connection.cursor()
        
        

        if status is not None:

            allowed_statuses = {
                "Pending",
                "Completed",
                "Overdue"
            }

            if status not in allowed_statuses:
                print("Invalid task status.")
                return []

            cursor.execute(
                """
                SELECT * FROM tasks
                WHERE status = ?
                ORDER BY id
                """,
                (status,)
            )

        else:

            cursor.execute(
                """
                SELECT * FROM tasks
                ORDER BY id
                """
            )

        tasks = cursor.fetchall()

        return [dict(task) for task in tasks]

    except Exception as error:
        print("Database error:", error)
        return []

    finally:
        connection.close()


def search_task_from_assistant(name):
    
    update_overdue_tasks()
    
    connection = create_connection()

    if connection is None:
        return []

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT * FROM tasks
            WHERE LOWER(name) LIKE LOWER(?)
            ORDER BY id
            """,
            (f"%{name.strip()}%",)
        )

        matches = [dict(task) for task in cursor.fetchall()]

        return matches

    except Exception as error:
        print("Database error:", error)
        return []

    finally:
        connection.close()


def delete_task_from_assistant(task_id):
    connection = create_connection()
    if connection is None:
        return False
    
    try:
        cursor = connection.cursor()
        
        cursor.execute("""
        DELETE FROM tasks WHERE id = ?               
        """, (task_id,))
        
        deleted = cursor.rowcount
        
        connection.commit()
        
        return deleted >0
    
    except sqlite3.Error as e:
        print("Database error:", e)
        connection.rollback()
        return False
    
    finally:
        connection.close()

def update_task_from_assistant(task_id, field, new_value):
    
    allowed_fields = ["name", "description", "due_date"]
    
    if field not in allowed_fields:
        return False
    
    if field == "due_date" and new_value is not None:
        new_value = normalize_due_date(new_value)
        
    if field == "name":
        if not new_value or not new_value.strip():
            print("Task name cannot be empty.")
            return False
        new_value = new_value.strip()
        
    if field == "description" and new_value is not None:
        new_value = new_value.strip() or None
        
        
    connection = create_connection()
    
    if connection is None:
        return False
    
    try:
        cursor = connection.cursor()
        
        query = f"""
        UPDATE tasks
        SET {field} = ?
        WHERE id = ?
        """
        cursor.execute(query,(new_value, task_id))
        
        updated = cursor.rowcount
        connection.commit()
        
        return updated >0
        
    except sqlite3.Error as e:
        print("Database error:", e)
        connection.rollback()
        return False
    
    finally:
        connection.close()

def complete_task_from_assistant(task_id):
    """
    Mark a task as Completed in SQLite.
    """

    connection = create_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE tasks
            SET status = ?
            WHERE id = ?
            """,
            ("Completed", task_id)
        )

        updated = cursor.rowcount
        connection.commit()

        return updated > 0

    except Exception as error:
        print("Database error:", error)
        connection.rollback()
        return False

    finally:
        connection.close()
        
def update_overdue_tasks():
    """
        Update the overdue task in sqlite database.
    """
    
    connection = create_connection()
    
    if connection is None:
        return False
    
    current_date = datetime.now(ZoneInfo("Asia/Kathmandu")).date()
    
    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, due_date
            FROM tasks
            WHERE status IN ('Pending', 'Overdue')
            AND due_date IS NOT NULL
        """)

        tasks = cursor.fetchall()

        for task in tasks:
            due_date = task["due_date"]

            if "/" in due_date:
                year, month, day = map(int, due_date.split("/"))
                due_date = nepali_datetime.date(
                    year, month, day
                ).to_datetime_date()

            else:
                due_date = datetime.strptime(
                    due_date, "%Y-%m-%d"
                ).date()

            new_status = "Overdue" if due_date < current_date  else "Pending"

            cursor.execute("""
                UPDATE tasks
                SET status = ?
                WHERE id = ?
            """, (new_status, task["id"]))

        connection.commit()
        return True
    
    except sqlite3.Error as e:
        print("Database error:", e)
        connection.rollback()
        return False

    finally:
        connection.close()
