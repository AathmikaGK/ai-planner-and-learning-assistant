'use client';

import { useState, useRef, useEffect } from 'react';
import { Subject } from '../lib/api';

interface SubjectListProps {
  subjects: Subject[];
  selectedSubject: Subject | null;
  onSelectSubject: (subject: Subject) => void;
  onEditSubject: (subject: Subject) => void;
  onDeleteSubject: (subject: Subject) => void;
}

export default function SubjectList({
  subjects,
  selectedSubject,
  onSelectSubject,
  onEditSubject,
  onDeleteSubject
}: SubjectListProps) {
  const [menuOpen, setMenuOpen] = useState<string | null>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(null);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleMenuClick = (e: React.MouseEvent, subjectId: string) => {
    e.stopPropagation();
    setMenuOpen(menuOpen === subjectId ? null : subjectId);
  };

  const handleEdit = (e: React.MouseEvent, subject: Subject) => {
    e.stopPropagation();
    setMenuOpen(null);
    onEditSubject(subject);
  };

  const handleDelete = (e: React.MouseEvent, subject: Subject) => {
    e.stopPropagation();
    setMenuOpen(null);
    onDeleteSubject(subject);
  };

  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold text-gray-500 uppercase mb-2">
        Your Subjects
      </h3>

      {subjects.length === 0 ? (
        <p className="text-gray-400 text-sm">
          No subjects yet. Add one to get started!
        </p>
      ) : (
        subjects.map((subject) => (
          <div
            key={subject.user_subject_id}
            className="relative"
          >
            <button
              onClick={() => onSelectSubject(subject)}
              className={`w-full text-left px-4 py-3 rounded-lg transition-colors flex items-center gap-3 ${
                selectedSubject?.user_subject_id === subject.user_subject_id
                  ? 'bg-blue-50 text-blue-700 font-medium'
                  : 'hover:bg-gray-100 text-gray-700'
              }`}
            >
              <div
                className="w-3 h-3 rounded-full flex-shrink-0"
                style={{ backgroundColor: subject.colour || '#3B82F6' }}
              />
              <div className="flex-1 min-w-0">
                <div className="font-medium truncate">{subject.subjects.subject_name}</div>
                {subject.subjects.subject_code && (
                  <div className="text-sm text-gray-500 truncate">
                    {subject.subjects.subject_code}
                  </div>
                )}
              </div>
              <button
                onClick={(e) => handleMenuClick(e, subject.user_subject_id)}
                className="p-1 hover:bg-gray-200 rounded opacity-0 group-hover:opacity-100 transition-opacity"
                style={{ opacity: menuOpen === subject.user_subject_id ? 1 : undefined }}
              >
                <svg className="w-5 h-5 text-gray-500" fill="currentColor" viewBox="0 0 24 24">
                  <circle cx="12" cy="6" r="1.5" />
                  <circle cx="12" cy="12" r="1.5" />
                  <circle cx="12" cy="18" r="1.5" />
                </svg>
              </button>
            </button>

            {menuOpen === subject.user_subject_id && (
              <div
                ref={menuRef}
                className="absolute right-2 top-full mt-1 bg-white rounded-lg shadow-lg border border-gray-200 py-1 z-10 min-w-[120px]"
              >
                <button
                  onClick={(e) => handleEdit(e, subject)}
                  className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-100 flex items-center gap-2"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                  </svg>
                  Edit
                </button>
                <button
                  onClick={(e) => handleDelete(e, subject)}
                  className="w-full px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50 flex items-center gap-2"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                  Delete
                </button>
              </div>
            )}
          </div>
        ))
      )}
    </div>
  );
}
