import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # API Keys
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    
    # Server Settings
    HOST = "0.0.0.0"
    PORT = 8000
    
    # Browser Use Settings
    BROWSER_HEADLESS = os.getenv("BROWSER_HEADLESS", "false").lower() == "true"
    BROWSER_TIMEOUT = 30000
    
    # Upload Settings
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    UPLOAD_DIR = "uploads"

settings = Settings()

# Validate required environment variables
if not settings.GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY environment variable is required")
if not settings.GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY environment variable is required")
