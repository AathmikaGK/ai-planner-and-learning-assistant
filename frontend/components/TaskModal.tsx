'use client';

import { useState, useEffect } from 'react';
import { Task, TaskCreateData, TaskUpdateData, Subject } from '@/lib/api';

interface TaskModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (data: TaskCreateData | TaskUpdateData) => Promise<void>;
  task?: Task | null; // For editing
  subjects: Subject[]; // Available subjects to link
  userEmail: string;
  prefilledDate?: Date; 
}

export default function TaskModal({
  isOpen,
  onClose,
  onSubmit,
  task,
  subjects,
  userEmail,
  prefilledDate  
}: TaskModalProps) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [dueDate, setDueDate] = useState('');
  const [priority, setPriority] = useState(3);
  const [subjectId, setSubjectId] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const isEdit = !!task;

  useEffect(() => {
  if (task) {
    setTitle(task.title);
    setDescription(task.description || '');
    setDueDate(task.due_date || '');
    setPriority(task.manual_priority || 3);
    setSubjectId(task.user_subject_id || '');
  } else if (prefilledDate) {  
    setDueDate(prefilledDate.toISOString().split('T')[0]);
  } else {  
    setTitle('');
    setDescription('');
    setDueDate('');
    setPriority(3);
    setSubjectId('');
  }
  setError('');
}, [task, isOpen, prefilledDate]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!title.trim()) {
      setError('Task title is required');
      return;
    }

    setLoading(true);
    setError('');

    try {
      if (isEdit) {
        const updateData: TaskUpdateData = {
          title: title.trim(),
          description: description.trim() || undefined,
          due_date: dueDate || null,
          manual_priority: priority,
          user_subject_id: subjectId || undefined
        };
        await onSubmit(updateData);
      } else {
        const createData: TaskCreateData = {
          user_email: userEmail,
          title: title.trim(),
          description: description.trim() || undefined,
          due_date: dueDate || undefined,
          manual_priority: priority,
          user_subject_id: subjectId || undefined,
          deadline_source: 'manual',
          deadline_confidence: 1.0
        };
        await onSubmit(createData);
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save task');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md mx-4">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b">
          <h2 className="text-lg font-semibold text-gray-900">
            {isEdit ? 'Edit Task' : 'Create Task'}
          </h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-4 space-y-4">
          {error && (
            <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg border border-red-200">
              {error}
            </div>
          )}

          {/* Show extraction info if this is an extracted task */}
          {task && task.deadline_source === 'extracted' && task.extracted_text_snippet && (
            <div className="p-3 bg-blue-50 text-blue-800 text-sm rounded-lg border border-blue-200">
              <div className="font-medium mb-1 flex items-center gap-2">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                AI Extracted ({Math.round(task.deadline_confidence * 100)}% confidence)
              </div>
              <p className="text-xs italic">&ldquo;{task.extracted_text_snippet}&rdquo;</p>
            </div>
          )}

          {/* Title */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Title <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-gray-900 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="e.g., Complete Chapter 5 exercises"
            />
          </div>

          {/* Description */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Description
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={2}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-gray-900 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="Additional details..."
            />
          </div>

          {/* Due Date and Priority row */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Due Date
              </label>
              <input
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-gray-900 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Priority (1-5)
              </label>
              <select
                value={priority}
                onChange={(e) => setPriority(Number(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-gray-900 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value={1}>1 - Low</option>
                <option value={2}>2</option>
                <option value={3}>3 - Medium</option>
                <option value={4}>4</option>
                <option value={5}>5 - High</option>
              </select>
            </div>
          </div>

          {/* Subject */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Link to Subject
            </label>
            <select
              value={subjectId}
              onChange={(e) => setSubjectId(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-gray-900 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              <option value="">No subject (standalone task)</option>
              {subjects.map((subject) => (
                <option key={subject.user_subject_id} value={subject.user_subject_id}>
                  {subject.subjects.subject_name}
                  {subject.subjects.subject_code && ` (${subject.subjects.subject_code})`}
                </option>
              ))}
            </select>
          </div>

          {/* Calculated priority preview (for edit mode) */}
          {isEdit && task && (
            <div className="text-sm text-gray-500 bg-gray-50 p-2 rounded">
              Calculated Priority Score: <span className="font-semibold">{Math.round(task.calculated_priority)}/100</span>
              <span className="text-xs ml-2">(Based on deadline urgency + subject difficulty + manual priority)</span>
            </div>
          )}

          {/* Action buttons */}
          <div className="flex gap-3 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300"
            >
              {loading ? 'Saving...' : (isEdit ? 'Update' : 'Create')}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
