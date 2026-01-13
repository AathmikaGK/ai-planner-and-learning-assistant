import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, MagicMock
from app.main import app  # Adjust import based on your main file location
from app.services.database import supabase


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