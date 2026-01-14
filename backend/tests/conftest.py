# conftest.py
import sys
from pathlib import Path
from dotenv import load_dotenv

# 1. Setup paths FIRST
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

# 2. Load environment variables BEFORE importing app modules
env_path = backend_dir / '.env'
load_dotenv(dotenv_path=env_path)

# 3. Now import everything
import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from main import app  # ← This imports your FastAPI app from main.py

@pytest.fixture
def client():
    """Create a test client for the FastAPI app"""
    return TestClient(app)


@pytest.fixture
def mock_supabase(monkeypatch):
    """Mock Supabase client for testing"""
    mock_db = MagicMock()
    monkeypatch.setattr("app.routes.subjects.supabase", mock_db)
    return mock_db


@pytest.fixture
def sample_subject_data():
    """Sample subject data for testing"""
    return {
        "user_email": "test@example.com",
        "subject_name": "Mathematics",
        "subject_code": "MATH101"
    }


@pytest.fixture
def sample_subject_response():
    """Sample subject response from database"""
    return {
        "subject_id": "sub_123",
        "subject_name": "Mathematics",
        "subject_code": "MATH101",
        "created_at": "2024-01-15T10:00:00"
    }


@pytest.fixture
def sample_user_subject_response():
    """Sample user_subject response from database"""
    return {
        "user_subject_id": "us_456",
        "user_email": "test@example.com",
        "subject_id": "sub_123",
        "created_at": "2024-01-15T10:00:00"
    }