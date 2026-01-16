const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api';

export interface Subject {
  user_subject_id: string;
  subject_id: string;
  difficulty_rating: number;
  priority: number;
  deadline: string | null;
  colour: string;
  subjects: {
    subject_id: string;
    subject_name: string;
    subject_code: string | null;
  };
}

export interface Material {
  material_id: string;
  file_name: string;
  storage_url: string;
  processing_status: string;
  upload_date: string;
  file_type: string;
  file_size: number;
}

export interface MaterialUploadResponse {
  material_id: string;
  file_name: string;
  storage_url: string;
  processing_status: string;
  message: string;
}

export interface SubjectCreateData {
  user_email: string;
  subject_name: string;
  subject_code?: string | null;
  difficulty_rating?: number;
  priority?: number;
  deadline?: string | null;
  colour?: string;
}

export interface SubjectUpdateData {
  subject_name?: string;
  subject_code?: string | null;
  difficulty_rating?: number;
  priority?: number;
  deadline?: string | null;
  colour?: string;
}

// Subjects API
export const subjectsApi = {
  getAll: async (userEmail: string): Promise<Subject[]> => {
    const res = await fetch(`${API_BASE_URL}/subjects/${userEmail}`);
    if (!res.ok) throw new Error('Failed to fetch subjects');
    const data = await res.json();
    return data.subjects || [];
  },

  create: async (data: SubjectCreateData) => {
    const res = await fetch(`${API_BASE_URL}/subjects/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to create subject');
    }
    return res.json();
  },

  update: async (userSubjectId: string, data: SubjectUpdateData) => {
    const res = await fetch(`${API_BASE_URL}/subjects/user-subject/${userSubjectId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to update subject');
    }
    return res.json();
  },

  delete: async (userSubjectId: string) => {
    const res = await fetch(`${API_BASE_URL}/subjects/user-subject/${userSubjectId}`, {
      method: 'DELETE'
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to delete subject');
    }
    return res.json();
  }
};

// Materials API
export const materialsApi = {
  upload: async (
    file: File, 
    userEmail: string, 
    subjectId: string, 
    topicId?: string
  ): Promise<MaterialUploadResponse> => {  // Specific return type
    const formData = new FormData();
    formData.append('file', file);
    formData.append('user_email', userEmail);
    formData.append('subject_id', subjectId);
    if (topicId) formData.append('topic_id', topicId);

    const res = await fetch(`${API_BASE_URL}/upload/material`, {
      method: 'POST',
      body: formData,
    });

    if (!res.ok) {
      let errorMessage = 'Upload failed';

      try {
        const errorData = await res.json();
        errorMessage = errorData.detail || errorMessage;
      } catch (e) {
        errorMessage = `Upload failed with status ${res.status}`;
      }

      throw new Error(errorMessage);
    }

    return res.json();
  },

  getBySubject: async (userSubjectId: string): Promise<Material[]> => {
    const res = await fetch(`${API_BASE_URL}/upload/materials/${userSubjectId}`);

    if (!res.ok) {
      let errorMessage = 'Failed to fetch materials';

      try {
        const errorData = await res.json();
        errorMessage = errorData.detail || errorMessage;
      } catch (e) {
        errorMessage = `Fetch failed with status ${res.status}`;
      }

      throw new Error(errorMessage);
    }

    const data = await res.json();
    return data.materials || [];
  },

  delete: async (materialId: string): Promise<void> => {
    const res = await fetch(`${API_BASE_URL}/upload/materials/${materialId}`, {
      method: 'DELETE',
    });

    if (!res.ok) {
      let errorMessage = 'Failed to delete material';

      try {
        const errorData = await res.json();
        errorMessage = errorData.detail || errorMessage;
      } catch (e) {
        errorMessage = `Delete failed with status ${res.status}`;
      }

      throw new Error(errorMessage);
    }
  }
};

// Chat API
export const chatApi = {
  ask: async (userSubjectId: string, question: string) => {
    const res = await fetch(`${API_BASE_URL}/chat/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_subject_id: userSubjectId, question })
    });
    
    if (!res.ok) {
      let errorMessage = 'Failed to get answer';
      
      try {
        const errorData = await res.json();
        errorMessage = errorData.detail || errorMessage;
      } catch (e) {
        errorMessage = `Request failed with status ${res.status}`;
      }
      
      throw new Error(errorMessage);
    }
    
    return res.json();
  }
};