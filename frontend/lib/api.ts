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

export interface ChatMessage {
  id?: string;
  conversation_id: string;
  user_email: string;
  question?: string;
  response?: string;
  message_type: 'user' | 'assistant';
  created_at?: string;
}

export interface ChatResponse {
  answer: string;
  conversation_id?: string;
}


// Subjects API
export const subjectsApi = {
  getAll: async (userEmail: string): Promise<Subject[]> => {
    const url = `${API_BASE_URL}/subjects/${userEmail}`;
    console.log('Calling API:', url);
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


export interface ChatMessage {
  id?: string;
  conversation_id: string;
  user_email: string;
  question?: string;
  response?: string;
  message_type: 'user' | 'assistant';
  created_at?: string;
}

export const chatApi = {
  ask: async (user_email: string, question: string, user_subject_id: string): Promise<ChatResponse> => {
    const res = await fetch(`${API_BASE_URL}/chat/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_email, question, user_subject_id })  // ✅ Added user_subject_id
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
  },
  
  getHistory: async (user_email: string, conversation_id: string): Promise<ChatMessage[]> => {
    const res = await fetch(
      `${API_BASE_URL}/chat/history?user_email=${encodeURIComponent(user_email)}&conversation_id=${encodeURIComponent(conversation_id)}`
    );
    if (!res.ok) {
      let errorMessage = 'Failed to load history';
      try {
        const errorData = await res.json();
        errorMessage = errorData.detail || errorMessage;
      } catch (e) {
        errorMessage = `Request failed with status ${res.status}`;
      }
      throw new Error(errorMessage);
    }
    return res.json();
  },
  
  saveMessage: async (data: {
    conversation_id: string;
    user_email: string;
    message_type: 'user' | 'assistant';
    question?: string;
    response?: string;
  }): Promise<void> => {
    const res = await fetch(`${API_BASE_URL}/chat/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      let errorMessage = 'Failed to save message';
      try {
        const errorData = await res.json();
        errorMessage = errorData.detail || errorMessage;
      } catch (e) {
        errorMessage = `Request failed with status ${res.status}`;
      }
      throw new Error(errorMessage);
    }
  }
};
// ============================================
// TASKS API
// ============================================

export interface Task {
  id: string;
  user_email: string;
  user_subject_id: string | null;
  material_id: string | null;
  title: string;
  description: string | null;
  due_date: string | null;
  deadline_confidence: number;
  deadline_source: 'manual' | 'extracted' | 'inferred';
  manual_priority: number;
  calculated_priority: number;
  status: 'pending' | 'in_progress' | 'completed';
  extracted_text_snippet: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  // Joined fields from view
  subject_name?: string;
  subject_code?: string;
  subject_difficulty?: number;
  subject_colour?: string;
  source_file?: string;
  blocks_count?: number;
  depends_on_count?: number;
  dependency_ids?: string[];
}

export interface TaskCreateData {
  user_email: string;
  title: string;
  description?: string;
  due_date?: string;
  user_subject_id?: string;
  material_id?: string;
  manual_priority?: number;
  deadline_confidence?: number;
  deadline_source?: 'manual' | 'extracted' | 'inferred';
}

export interface TaskUpdateData {
  title?: string;
  description?: string;
  due_date?: string | null;
  manual_priority?: number;
  status?: 'pending' | 'in_progress' | 'completed';
  user_subject_id?: string;
}

export const tasksApi = {
  // Get all tasks for a user (ranked by priority)
  getAll: async (
    userEmail: string,
    status?: string,
    subjectId?: string
  ): Promise<Task[]> => {
    let url = `${API_BASE_URL}/tasks/${userEmail}`;
    const params = new URLSearchParams();
    if (status) params.append('status', status);
    if (subjectId) params.append('subject_id', subjectId);
    if (params.toString()) url += `?${params.toString()}`;

    const res = await fetch(url);
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to fetch tasks');
    }
    return res.json();
  },

  // Get a single task
  get: async (taskId: string): Promise<Task> => {
    const res = await fetch(`${API_BASE_URL}/tasks/detail/${taskId}`);
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to fetch task');
    }
    return res.json();
  },

  // Create a new task
  create: async (data: TaskCreateData): Promise<{ message: string; task: Task }> => {
    const res = await fetch(`${API_BASE_URL}/tasks/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to create task');
    }
    return res.json();
  },

  // Update a task
  update: async (taskId: string, data: TaskUpdateData): Promise<{ message: string; task: Task }> => {
    const res = await fetch(`${API_BASE_URL}/tasks/${taskId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to update task');
    }
    return res.json();
  },

  // Delete a task
  delete: async (taskId: string): Promise<void> => {
    const res = await fetch(`${API_BASE_URL}/tasks/${taskId}`, {
      method: 'DELETE'
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to delete task');
    }
  },

  // Mark task as completed
  complete: async (taskId: string): Promise<{ message: string; task: Task }> => {
    const res = await fetch(`${API_BASE_URL}/tasks/${taskId}/complete`, {
      method: 'POST'
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to complete task');
    }
    return res.json();
  },

  // Mark task as pending (uncomplete)
  uncomplete: async (taskId: string): Promise<{ message: string; task: Task }> => {
    const res = await fetch(`${API_BASE_URL}/tasks/${taskId}/uncomplete`, {
      method: 'POST'
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to uncomplete task');
    }
    return res.json();
  },

  // Add dependency
  addDependency: async (taskId: string, dependsOnTaskId: string): Promise<void> => {
    const res = await fetch(
      `${API_BASE_URL}/tasks/${taskId}/dependencies?depends_on_task_id=${dependsOnTaskId}`,
      { method: 'POST' }
    );
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to add dependency');
    }
  },

  // Remove dependency
  removeDependency: async (taskId: string, dependsOnTaskId: string): Promise<void> => {
    const res = await fetch(
      `${API_BASE_URL}/tasks/${taskId}/dependencies/${dependsOnTaskId}`,
      { method: 'DELETE' }
    );
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to remove dependency');
    }
  },

  // Get task dependencies
  getDependencies: async (taskId: string) => {
    const res = await fetch(`${API_BASE_URL}/tasks/${taskId}/dependencies`);
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to fetch dependencies');
    }
    return res.json();
  },

  // Recalculate all priorities
  recalculatePriorities: async (userEmail: string): Promise<{ message: string; count: number }> => {
    const res = await fetch(`${API_BASE_URL}/tasks/recalculate-priorities/${userEmail}`, {
      method: 'POST'
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || 'Failed to recalculate priorities');
    }
    return res.json();
  }
};