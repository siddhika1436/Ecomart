import json
import os
import hashlib

class DatabaseManager:
    def __init__(self):
        self.db_file = "data/users.json"
        self.ensure_db_file()
    
    def ensure_db_file(self):
        """Ensure data directory and users.json file exist"""
        os.makedirs("data", exist_ok=True)
        if not os.path.exists(self.db_file):
            with open(self.db_file, 'w') as f:
                json.dump({"users": []}, f)
    
    def load_data(self):
        """Load user data from JSON file"""
        try:
            with open(self.db_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {"users": []}
    
    def save_data(self, data):
        """Save user data to JSON file"""
        try:
            with open(self.db_file, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving data: {e}")
            return False
    
    def hash_password(self, password):
        """Hash password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()

# Global database manager instance
db_manager = DatabaseManager()

def register_user(username, password, role="user"):
    """Register a new user with hashed password"""
    try:
        data = db_manager.load_data()
        
        # Check if username already exists
        for user in data.get("users", []):
            if user["username"] == username:
                return False
        
        # Add new user with hashed password
        hashed_password = db_manager.hash_password(password)
        data["users"].append({
            "username": username,
            "password": hashed_password,
            "role": role
        })
        
        return db_manager.save_data(data)
        
    except Exception as e:
        print(f"Registration error: {e}")
        return False

def authenticate_user(username, password):
    """Authenticate user with username and password"""
    try:
        data = db_manager.load_data()
        hashed_password = db_manager.hash_password(password)
        
        for user in data.get("users", []):
            if (user["username"] == username and 
                user["password"] == hashed_password):
                return {
                    "username": username, 
                    "role": user["role"]
                }
        
        return None
        
    except Exception as e:
        print(f"Authentication error: {e}")
        return None

def get_all_users():
    """Get all registered users (admin function)"""
    try:
        data = db_manager.load_data()
        return data.get("users", [])
    except Exception as e:
        print(f"Error getting users: {e}")
        return []

def update_user_role(username, new_role):
    """Update user role (admin function)"""
    try:
        data = db_manager.load_data()
        
        for user in data["users"]:
            if user["username"] == username:
                user["role"] = new_role
                return db_manager.save_data(data)
        
        return False
        
    except Exception as e:
        print(f"Error updating user role: {e}")
        return False

def delete_user(username):
    """Delete a user (admin function)"""
    try:
        data = db_manager.load_data()
        
        data["users"] = [user for user in data["users"] 
                        if user["username"] != username]
        
        return db_manager.save_data(data)
        
    except Exception as e:
        print(f"Error deleting user: {e}")
        return False
