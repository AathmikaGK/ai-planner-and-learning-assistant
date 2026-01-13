'use client';

import { useState, useEffect } from 'react';
import { subjectsApi, Subject } from '@/lib/api';
import SubjectList from '@/components/SubjectList';
import MaterialUpload from '@/components/MaterialUpload';
import ChatBox from '@/components/ChatBox';

export default function Dashboard() {
  const [userEmail] = useState('user@example.com'); //  Add auth later
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubject, setSelectedSubject] = useState<Subject | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSubjects();
  }, []);

  const loadSubjects = async () => {
    try {
      const data = await subjectsApi.getAll(userEmail);
      setSubjects(data);
      if (data.length > 0 && !selectedSubject) {
        setSelectedSubject(data[0]);
      }
    } catch (error) {
      console.error('Failed to load subjects:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAddSubject = async () => {
    const subjectName = prompt('Enter subject name:');
    const subjectCode = prompt('Enter subject code (optional):');
    
    if (subjectName) {
      try {
        await subjectsApi.create(userEmail, subjectName, subjectCode || undefined);
        await loadSubjects();
      } catch (error) {
        alert('Failed to create subject');
      }
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-lg text-gray-600">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-4">
        <h1 className="text-2xl font-bold text-gray-900">AI Learning Assistant</h1>
      </header>

      <div className="flex h-[calc(100vh-73px)]">
        {/* Sidebar */}
        <aside className="w-80 bg-white border-r border-gray-200 p-4 overflow-y-auto">
          <button
            onClick={handleAddSubject}
            className="w-full bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 mb-4 font-medium"
          >
            + Add Subject
          </button>

          <SubjectList
            subjects={subjects}
            selectedSubject={selectedSubject}
            onSelectSubject={setSelectedSubject}
          />
        </aside>

        {/* Main Content */}
        <main className="flex-1 flex flex-col">
          {selectedSubject ? (
            <>
              {/* Upload Section */}
              <div className="p-6 border-b border-gray-200 bg-white">
                <h2 className="text-xl font-semibold mb-4">
                  {selectedSubject.subjects.subject_name}
                  {selectedSubject.subjects.subject_code && (
                    <span className="text-gray-500 text-base ml-2">
                      ({selectedSubject.subjects.subject_code})
                    </span>
                  )}
                </h2>
                <MaterialUpload
                  userEmail={userEmail}
                  subjectId={selectedSubject.subject_id}
                  userSubjectId={selectedSubject.user_subject_id}
                  topic_id={null} 
                />
              </div>

              {/* Chat Section */}
              <div className="flex-1 overflow-hidden">
                <ChatBox userSubjectId={selectedSubject.user_subject_id} />
              </div>
            </>
          ) : (
            <div className="flex items-center justify-center h-full text-gray-500">
              <div className="text-center">
                <p className="text-xl font-medium mb-2">No subject selected</p>
                <p className="text-sm">Create a new subject to get started</p>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}