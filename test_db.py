from sqlalchemy import create_engine, text
import os

# Your connection details
PROJECT_REF = "bhrjkbtejreepnhvfzvj"  # Your project ref
PASSWORD = "080789434Jr$$73"
HOST = "aws-0-us-east-1.pooler.supabase.com"
PORT = "6543"
DB = "postgres"

# Build the connection string
DATABASE_URL = f"postgresql://postgres.{PROJECT_REF}:{PASSWORD}@{HOST}:{PORT}/{DB}"

def test_connection():
    try:
        # Create engine with minimal settings for testing
        engine = create_engine(
            DATABASE_URL,
            pool_size=1,
            max_overflow=0,
            pool_pre_ping=True
        )
        
        with engine.connect() as conn:
            # Simple test query
            result = conn.execute(text("SELECT 1 as test"))
            print(f"✅ Connection successful! Result: {result.fetchone()}")
            
            # Check PostgreSQL version
            version = conn.execute(text("SELECT version()"))
            print(f"📦 PostgreSQL version: {version.fetchone()[0]}")
            
            # List tables (optional)
            tables = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """))
            print("📋 Tables in database:")
            for row in tables:
                print(f"  - {row[0]}")
            
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False
    return True

if __name__ == "__main__":
    test_connection()