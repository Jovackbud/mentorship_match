# debug_config.py
from src.config import get_settings

settings = get_settings()
print("=== Current Settings ===")
print(f"POSTGRES_USER: {settings.POSTGRES_USER}")
print(f"POSTGRES_HOST: {settings.POSTGRES_HOST}")
print(f"POSTGRES_PORT: {settings.POSTGRES_PORT}")
print(f"POSTGRES_DB: {settings.POSTGRES_DB}")
print(f"POSTGRES_PASSWORD: {'*' * len(settings.POSTGRES_PASSWORD)}")
print("========================")