import json
import os

History_file = os.path.join(os.path.dirname(__file__), "conversation_history.json")

def load_conversation_history():
    if not os.path.exists(History_file):
        return []
    
    try:
        with open(History_file, "r") as file:
            return json.load(file)
    
        if not instance(history, list):
            print("Invalid history format.")
            return []
        
        return history
    
    except (json.JSONDecodeError, OSError) as e:
        print("Error loading conversation history:", e)
        return []
            
def save_conversation_history(history):
    
    try:
        with open(History_file, "w") as file:
            json.dump(history, file, indent = 4)
            
        return True
    
    except (OSError, TypeError) as e:
        print("Error saving conversation history:", e)
        return False

def add_message(history, role, content):
    
    message = {
        "role": role,
        "content": content
    }
    
    history.append(message)
    return save_conversation_history(history)
        