# test_auth.py
from src.database import SessionLocal
from src.models import User
from src.security import get_password_hash, verify_password

def create_test_user():
    db = SessionLocal()
    try:
        password = "testpass123"
        hashed = get_password_hash(password)
        print(f"✅ Password hashed successfully")
        print(f"Hash: {hashed[:30]}...")  # Show first 30 chars
        
        user = User(
            username="testuser",
            hashed_password=hashed,
            is_active=True
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        print(f"✅ User created: {user.username} (ID: {user.id})")
        
        # Test verification
        if verify_password(password, user.hashed_password):
            print("✅ Password verification successful!")
        else:
            print("❌ Password verification failed!")
        
        # Test wrong password
        if not verify_password("wrongpassword", user.hashed_password):
            print("✅ Wrong password correctly rejected!")
        else:
            print("❌ Wrong password was incorrectly accepted!")
        
        return user
        
    except Exception as e:
        print(f"❌ Error creating user: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        return None
    finally:
        db.close()

if __name__ == "__main__":
    create_test_user()