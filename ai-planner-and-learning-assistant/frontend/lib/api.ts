const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api';

export interface Subject {
  user_subject_id: string;
  subject_id: string;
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
}

// Subjects API
export const subjectsApi = {
  getAll: async (userEmail: string): Promise<Subject[]> => {
    const res = await fetch(`${API_BASE_URL}/subjects/${userEmail}`);
    if (!res.ok) throw new Error('Failed to fetch subjects');
    const data = await res.json();
    return data.subjects || [];
  },

  create: async (userEmail: string, subjectName: string, subjectCode?: string) => {
    const res = await fetch(`${API_BASE_URL}/subjects/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        user_email: userEmail, 
        subject_name: subjectName, 
        subject_code: subjectCode 
      })
    });
    if (!res.ok) {
      const error = await res.json();  // ✅ Better error handling
      throw new Error(error.detail || 'Failed to create subject');
    }
    return res.json();
  }
};


// Materials API
export const materialsApi = {
  upload: async (file: File, userEmail: string, subjectId: string, topicId?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('user_email', userEmail);
    formData.append('subject_id', subjectId);
    if (topicId) formData.append('topic_id', topicId);

    const res = await fetch(`${API_BASE_URL}/upload/material`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) throw new Error('Failed to upload material');
    return res.json();
  },

  getBySubject: async (userSubjectId: string): Promise<Material[]> => {
    const res = await fetch(`${API_BASE_URL}/upload/materials/${userSubjectId}`);
    if (!res.ok) throw new Error('Failed to fetch materials');
    const data = await res.json();
    return data.materials || [];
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
    if (!res.ok) throw new Error('Failed to get answer');
    return res.json();
  }
};