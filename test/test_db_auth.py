#!/usr/bin/env python3
"""
Test script to verify PostgreSQL authentication
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
import os
import bcrypt

load_dotenv()

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'chatbotDB'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'P@ssw0rd1')
}

def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def test_db():
    """Test database connection and user operations"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = True
        
        print("✅ Database connection successful!")
        
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # Check existing users
            cur.execute("SELECT username, created_at FROM users")
            users = cur.fetchall()
            print(f"\n📊 Existing users: {len(users)}")
            for user in users:
                print(f"  - {user['username']} (created: {user['created_at']})")
            
            # Create test user if not exists
            test_username = "admin"
            test_password = "admin123"
            
            cur.execute("SELECT username FROM users WHERE username = %s", (test_username,))
            if not cur.fetchone():
                print(f"\n➕ Creating test user '{test_username}'...")
                password_hash = hash_password(test_password)
                cur.execute(
                    "INSERT INTO users (username, password_hash, email) VALUES (%s, %s, %s)",
                    (test_username, password_hash, "admin@example.com")
                )
                print(f"✅ Test user created: {test_username} / {test_password}")
            else:
                print(f"\n✅ Test user '{test_username}' already exists")
            
            # Test authentication
            print(f"\n🔐 Testing authentication for '{test_username}'...")
            cur.execute(
                "SELECT password_hash FROM users WHERE username = %s",
                (test_username,)
            )
            result = cur.fetchone()
            
            if result:
                is_valid = verify_password(test_password, result['password_hash'])
                if is_valid:
                    print(f"✅ Authentication successful!")
                    
                    # Update last login
                    cur.execute(
                        "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE username = %s",
                        (test_username,)
                    )
                    print(f"✅ Last login updated")
                else:
                    print(f"❌ Authentication failed - password mismatch")
            else:
                print(f"❌ User not found")
        
        conn.close()
        
        print("\n" + "="*50)
        print("Test credentials:")
        print(f"  Username: {test_username}")
        print(f"  Password: {test_password}")
        print("="*50)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_db()
