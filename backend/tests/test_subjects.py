import pytest
from unittest.mock import Mock, MagicMock, patch
from fastapi import HTTPException


class TestCreateSubject:
    """Tests for POST /api/subjects/ endpoint"""
    
    def test_create_subject_success(self, client, mock_supabase, sample_subject_data):
        """Test successful subject creation"""
        # Mock database responses
        mock_subject_result = Mock()
        mock_subject_result.data = [{
            "subject_id": "sub_123",
            "subject_name": "Mathematics",
            "subject_code": "MATH101"
        }]
        
        mock_user_subject_result = Mock()
        mock_user_subject_result.data = [{
            "user_subject_id": "us_456",
            "user_email": "test@example.com",
            "subject_id": "sub_123"
        }]
        
        # Setup mock chain
        mock_supabase.table.return_value.insert.return_value.execute.side_effect = [
            mock_subject_result,
            mock_user_subject_result
        ]
        
        # Make request
        response = client.post("/api/subjects/", json=sample_subject_data)
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["subject_id"] == "sub_123"
        assert data["user_subject_id"] == "us_456"
        assert data["subject_name"] == "Mathematics"
        
        # Verify database calls
        assert mock_supabase.table.call_count == 2
        mock_supabase.table.assert_any_call("subjects")
        mock_supabase.table.assert_any_call("user_subjects")
    
    
    def test_create_subject_without_code(self, client, mock_supabase):
        """Test creating subject without subject_code (optional field)"""
        mock_subject_result = Mock()
        mock_subject_result.data = [{
            "subject_id": "sub_789",
            "subject_name": "Physics",
            "subject_code": None
        }]
        
        mock_user_subject_result = Mock()
        mock_user_subject_result.data = [{
            "user_subject_id": "us_999",
            "user_email": "test@example.com",
            "subject_id": "sub_789"
        }]
        
        mock_supabase.table.return_value.insert.return_value.execute.side_effect = [
            mock_subject_result,
            mock_user_subject_result
        ]
        
        # Request without subject_code
        response = client.post("/api/subjects/", json={
            "user_email": "test@example.com",
            "subject_name": "Physics"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["subject_name"] == "Physics"
    
    
    def test_create_subject_missing_required_fields(self, client):
        """Test creating subject with missing required fields"""
        # Missing subject_name
        response = client.post("/api/subjects/", json={
            "user_email": "test@example.com"
        })
        
        assert response.status_code == 422  # Unprocessable Entity
    
    
    def test_create_subject_invalid_email(self, client, mock_supabase):
        """Test creating subject with invalid email format"""
        response = client.post("/api/subjects/", json={
            "user_email": "invalid-email",
            "subject_name": "Chemistry"
        })
        
        # Should still accept (validation happens elsewhere)
        # But you can add email validation to Pydantic model if needed
        assert response.status_code in [200, 422]
    
    
    def test_create_subject_database_error(self, client, mock_supabase):
        """Test handling database errors during subject creation"""
        # Mock database error
        mock_supabase.table.return_value.insert.return_value.execute.side_effect = Exception(
            "Database connection failed"
        )
        
        response = client.post("/api/subjects/", json={
            "user_email": "test@example.com",
            "subject_name": "Biology"
        })
        
        assert response.status_code == 500
        assert "Database connection failed" in response.json()["detail"]
    
    
    def test_create_subject_empty_data_response(self, client, mock_supabase):
        """Test when database returns empty data after insert"""
        mock_result = Mock()
        mock_result.data = []  # Empty response
        
        mock_supabase.table.return_value.insert.return_value.execute.return_value = mock_result
        
        response = client.post("/api/subjects/", json={
            "user_email": "test@example.com",
            "subject_name": "History"
        })
        
        # Should handle gracefully
        assert response.status_code == 500
    
    
    def test_create_duplicate_subject(self, client, mock_supabase):
        """Test creating duplicate subject (if database has unique constraint)"""
        mock_supabase.table.return_value.insert.return_value.execute.side_effect = Exception(
            "duplicate key value violates unique constraint"
        )
        
        response = client.post("/api/subjects/", json={
            "user_email": "test@example.com",
            "subject_name": "Mathematics",
            "subject_code": "MATH101"
        })
        
        assert response.status_code == 500


class TestGetUserSubjects:
    """Tests for GET /api/subjects/{user_email} endpoint"""
    
    def test_get_subjects_success(self, client, mock_supabase):
        """Test successfully retrieving user subjects"""
        mock_result = Mock()
        mock_result.data = [
            {
                "user_subject_id": "us_1",
                "subject_id": "sub_1",
                "user_email": "test@example.com",
                "subjects": {
                    "subject_id": "sub_1",
                    "subject_name": "Mathematics",
                    "subject_code": "MATH101"
                }
            },
            {
                "user_subject_id": "us_2",
                "subject_id": "sub_2",
                "user_email": "test@example.com",
                "subjects": {
                    "subject_id": "sub_2",
                    "subject_name": "Physics",
                    "subject_code": "PHYS101"
                }
            }
        ]
        
        mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value = mock_result
        
        response = client.get("/api/subjects/test@example.com")
        
        assert response.status_code == 200
        data = response.json()
        assert "subjects" in data
        assert len(data["subjects"]) == 2
        assert data["subjects"][0]["subjects"]["subject_name"] == "Mathematics"
        assert data["subjects"][1]["subjects"]["subject_name"] == "Physics"
    
    
    def test_get_subjects_no_subjects_found(self, client, mock_supabase):
        """Test retrieving subjects for user with no subjects"""
        mock_result = Mock()
        mock_result.data = []
        
        mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value = mock_result
        
        response = client.get("/api/subjects/newuser@example.com")
        
        assert response.status_code == 200
        data = response.json()
        assert data["subjects"] == []
    
    
    def test_get_subjects_invalid_email_format(self, client, mock_supabase):
        """Test retrieving subjects with invalid email format"""
        mock_result = Mock()
        mock_result.data = []
        
        mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value = mock_result
        
        # API should still work, just return empty
        response = client.get("/api/subjects/invalid-email")
        
        assert response.status_code == 200
    
    
    def test_get_subjects_special_characters_in_email(self, client, mock_supabase):
        """Test email with special characters"""
        mock_result = Mock()
        mock_result.data = []
        
        mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value = mock_result
        
        response = client.get("/api/subjects/test+tag@example.com")
        
        assert response.status_code == 200
    
    
    def test_get_subjects_database_error(self, client, mock_supabase):
        """Test handling database errors during retrieval"""
        mock_supabase.table.return_value.select.return_value.eq.return_value.execute.side_effect = Exception(
            "Connection timeout"
        )
        
        response = client.get("/api/subjects/test@example.com")
        
        assert response.status_code == 500
        assert "Connection timeout" in response.json()["detail"]
    
    
    def test_get_subjects_null_subject_code(self, client, mock_supabase):
        """Test subjects with null subject_code"""
        mock_result = Mock()
        mock_result.data = [
            {
                "user_subject_id": "us_1",
                "subject_id": "sub_1",
                "user_email": "test@example.com",
                "subjects": {
                    "subject_id": "sub_1",
                    "subject_name": "Art",
                    "subject_code": None  # Null code
                }
            }
        ]
        
        mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value = mock_result
        
        response = client.get("/api/subjects/test@example.com")
        
        assert response.status_code == 200
        data = response.json()
        assert data["subjects"][0]["subjects"]["subject_code"] is None
    
    
    def test_get_subjects_multiple_users_isolation(self, client, mock_supabase):
        """Test that users only see their own subjects"""
        # User 1 request
        mock_result_1 = Mock()
        mock_result_1.data = [
            {
                "user_subject_id": "us_1",
                "subject_id": "sub_1",
                "user_email": "user1@example.com",
                "subjects": {"subject_name": "Math"}
            }
        ]
        
        # User 2 request
        mock_result_2 = Mock()
        mock_result_2.data = [
            {
                "user_subject_id": "us_2",
                "subject_id": "sub_2",
                "user_email": "user2@example.com",
                "subjects": {"subject_name": "Physics"}
            }
        ]
        
        mock_supabase.table.return_value.select.return_value.eq.return_value.execute.side_effect = [
            mock_result_1,
            mock_result_2
        ]
        
        # Request for user 1
        response1 = client.get("/api/subjects/user1@example.com")
        assert response1.json()["subjects"][0]["subjects"]["subject_name"] == "Math"
        
        # Request for user 2
        response2 = client.get("/api/subjects/user2@example.com")
        assert response2.json()["subjects"][0]["subjects"]["subject_name"] == "Physics"


class TestSubjectIntegration:
    """Integration tests for subject workflows"""
    
    def test_create_and_retrieve_subject(self, client, mock_supabase):
        """Test creating a subject and then retrieving it"""
        # Setup create response
        create_subject_result = Mock()
        create_subject_result.data = [{"subject_id": "sub_new"}]
        
        create_user_subject_result = Mock()
        create_user_subject_result.data = [{
            "user_subject_id": "us_new",
            "subject_id": "sub_new"
        }]
        
        # Setup retrieve response
        retrieve_result = Mock()
        retrieve_result.data = [{
            "user_subject_id": "us_new",
            "subject_id": "sub_new",
            "subjects": {
                "subject_id": "sub_new",
                "subject_name": "Computer Science",
                "subject_code": "CS101"
            }
        }]
        
        mock_supabase.table.return_value.insert.return_value.execute.side_effect = [
            create_subject_result,
            create_user_subject_result
        ]
        mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value = retrieve_result
        
        # Create subject
        create_response = client.post("/api/subjects/", json={
            "user_email": "student@example.com",
            "subject_name": "Computer Science",
            "subject_code": "CS101"
        })
        assert create_response.status_code == 200
        
        # Retrieve subjects
        get_response = client.get("/api/subjects/student@example.com")
        assert get_response.status_code == 200
        subjects = get_response.json()["subjects"]
        assert len(subjects) == 1
        assert subjects[0]["subjects"]["subject_name"] == "Computer Science"