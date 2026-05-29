# backend/config.py
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    GROK_API_KEY = os.getenv('GROK_API_KEY')
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    GROK_MODEL = os.getenv('GROK_MODEL', 'openai/gpt-oss-20b')
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')
    UPLOAD_FOLDER  = os.getenv('UPLOAD_FOLDER', 'uploads')
    MAX_FILE_SIZE_MB = int(os.getenv('MAX_FILE_SIZE_MB', 10))
    ALLOWED_EXTENSIONS = {'pdf', 'docx'}
    CORS_ORIGIN    = os.getenv('CORS_ORIGIN', 'http://localhost:3000')
    SECRET_KEY     = os.getenv('SECRET_KEY', 'dev-secret')