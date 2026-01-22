'use client';

import { useState, useEffect } from 'react';
import {
  subjectsApi,
  Subject,
  materialsApi,
  Material,
  SubjectCreateData,
  SubjectUpdateData,
  tasksApi,
  Task,
  TaskCreateData,
  TaskUpdateData
} from '@/lib/api';
import SubjectList from '@/components/SubjectList';
import SubjectModal from '@/components/SubjectModal';
import MaterialUpload from '@/components/MaterialUpload';
import ChatBox from '@/components/ChatBox';
import TaskList from '@/components/TaskList';
import TaskModal from '@/components/TaskModal';
import Calendar from '@/components/Calendar';
import MiniCalendar from '@/components/MiniCalendar';

type SidebarTab = 'subjects' | 'files' | 'tasks' | 'calendar';

export default function Dashboard() {
  const [userEmail] = useState('user@example.com'); //  Add auth later
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubject, setSelectedSubject] = useState<Subject | null>(null);
  const [loading, setLoading] = useState(true);
  const [sidebarTab, setSidebarTab] = useState<SidebarTab>('subjects');
  const [materials, setMaterials] = useState<Material[]>([]);
  const [materialsLoading, setMaterialsLoading] = useState(false);
  const [deletingMaterial, setDeletingMaterial] = useState<string | null>(null);

  // Subject modal state
  const [isSubjectModalOpen, setIsSubjectModalOpen] = useState(false);
  const [editingSubject, setEditingSubject] = useState<Subject | null>(null);

  // Tasks state
  const [tasks, setTasks] = useState<Task[]>([]);
  const [tasksLoading, setTasksLoading] = useState(false);
  const [isTaskModalOpen, setIsTaskModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);

  // Calendar state
  const [selectedDate, setSelectedDate] = useState<Date | undefined>(undefined);

  useEffect(() => {
    loadSubjects();
    loadTasks();
  }, []);

  useEffect(() => {
    if (selectedSubject && sidebarTab === 'files') {
      loadMaterials();
    }
  }, [selectedSubject, sidebarTab]);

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

  const loadMaterials = async () => {
    if (!selectedSubject) return;
    setMaterialsLoading(true);
    try {
      const data = await materialsApi.getBySubject(selectedSubject.user_subject_id);
      setMaterials(data);
    } catch (error) {
      console.error('Failed to load materials:', error);
    } finally {
      setMaterialsLoading(false);
    }
  };

  const loadTasks = async () => {
    setTasksLoading(true);
    try {
      const data = await tasksApi.getAll(userEmail);
      setTasks(data);
    } catch (error) {
      console.error('Failed to load tasks:', error);
    } finally {
      setTasksLoading(false);
    }
  };

  // Subject handlers
  const handleAddSubject = () => {
    setEditingSubject(null);
    setIsSubjectModalOpen(true);
  };

  const handleEditSubject = (subject: Subject) => {
    setEditingSubject(subject);
    setIsSubjectModalOpen(true);
  };

  const handleDeleteSubject = async (subject: Subject) => {
    if (!confirm(`Delete "${subject.subjects.subject_name}"? This will also delete all associated materials.`)) {
      return;
    }

    try {
      await subjectsApi.delete(subject.user_subject_id);
      if (selectedSubject?.user_subject_id === subject.user_subject_id) {
        setSelectedSubject(null);
      }
      await loadSubjects();
    } catch (error) {
      console.error('Failed to delete subject:', error);
      alert('Failed to delete subject');
    }
  };

  const handleSubjectModalSubmit = async (data: SubjectCreateData | SubjectUpdateData) => {
    if (editingSubject) {
      await subjectsApi.update(editingSubject.user_subject_id, data as SubjectUpdateData);
    } else {
      await subjectsApi.create(data as SubjectCreateData);
    }
    await loadSubjects();
    if (editingSubject && selectedSubject?.user_subject_id === editingSubject.user_subject_id) {
      const updatedSubjects = await subjectsApi.getAll(userEmail);
      const updated = updatedSubjects.find(s => s.user_subject_id === editingSubject.user_subject_id);
      if (updated) setSelectedSubject(updated);
    }
  };

  // Material handlers
  const handleUploadSuccess = () => {
    if (sidebarTab === 'files') {
      loadMaterials();
    }
    // Reload tasks in case deadlines were extracted
    loadTasks();
  };

  const handleDeleteMaterial = async (materialId: string, fileName: string) => {
    if (!confirm(`Delete "${fileName}"?`)) return;

    setDeletingMaterial(materialId);
    try {
      await materialsApi.delete(materialId);
      setMaterials(materials.filter(m => m.material_id !== materialId));
    } catch (error) {
      console.error('Failed to delete material:', error);
      alert('Failed to delete file');
    } finally {
      setDeletingMaterial(null);
    }
  };

  // Task handlers
  const handleAddTask = () => {
    setEditingTask(null);
    setIsTaskModalOpen(true);
  };

  const handleTaskClick = (task: Task) => {
    setEditingTask(task);
    setIsTaskModalOpen(true);
  };

  const handleToggleComplete = async (task: Task) => {
    try {
      if (task.status === 'completed') {
        await tasksApi.uncomplete(task.id);
      } else {
        await tasksApi.complete(task.id);
      }
      await loadTasks();
    } catch (error) {
      console.error('Failed to toggle task:', error);
      alert('Failed to update task');
    }
  };

  const handleDeleteTask = async (task: Task) => {
    if (!confirm(`Delete "${task.title}"?`)) return;

    try {
      await tasksApi.delete(task.id);
      await loadTasks();
    } catch (error) {
      console.error('Failed to delete task:', error);
      alert('Failed to delete task');
    }
  };

  const handleTaskModalSubmit = async (data: TaskCreateData | TaskUpdateData) => {
    if (editingTask) {
      await tasksApi.update(editingTask.id, data as TaskUpdateData);
    } else {
      await tasksApi.create(data as TaskCreateData);
    }
    await loadTasks();
  };

  // Calendar handlers
  const handleCalendarTaskClick = (task: Task) => {
    setEditingTask(task);
    setIsTaskModalOpen(true);
  };

  const handleCalendarDateClick = (date: Date) => {
    setSelectedDate(date);
    // Optionally open task creation modal with pre-filled date
    setEditingTask(null);
    setIsTaskModalOpen(true);
  };

  const getHighlightedDates = () => {
    return tasks
      .filter(t => t.due_date)
      .map(t => new Date(t.due_date!));
  };

  // Helper functions
  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
  };

  const getStatusDot = (status: string) => {
    switch (status) {
      case 'processed':
        return <span className="w-2 h-2 rounded-full bg-green-500" title="Ready" />;
      case 'processing':
        return <span className="w-2 h-2 rounded-full bg-yellow-500 animate-pulse" title="Processing" />;
      case 'failed':
        return <span className="w-2 h-2 rounded-full bg-red-500" title="Failed" />;
      default:
        return <span className="w-2 h-2 rounded-full bg-gray-400" />;
    }
  };

  // Count pending tasks for badge
  const pendingTasksCount = tasks.filter(t => t.status !== 'completed').length;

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
        <aside className="w-72 bg-white border-r border-gray-200 flex flex-col">
          {/* Sidebar Tabs */}
          <div className="flex border-b border-gray-200">
            <button
              onClick={() => setSidebarTab('subjects')}
              className={`flex-1 py-3 text-sm font-medium transition-colors ${
                sidebarTab === 'subjects'
                  ? 'text-blue-600 border-b-2 border-blue-600 bg-blue-50'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
            >
              Subjects
            </button>
            <button
              onClick={() => setSidebarTab('files')}
              className={`flex-1 py-3 text-sm font-medium transition-colors ${
                sidebarTab === 'files'
                  ? 'text-blue-600 border-b-2 border-blue-600 bg-blue-50'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
            >
              Files
            </button>
            <button
              onClick={() => setSidebarTab('tasks')}
              className={`flex-1 py-3 text-sm font-medium transition-colors relative ${
                sidebarTab === 'tasks'
                  ? 'text-blue-600 border-b-2 border-blue-600 bg-blue-50'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
            >
              Tasks
              {pendingTasksCount > 0 && (
                <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs w-5 h-5 rounded-full flex items-center justify-center">
                  {pendingTasksCount > 9 ? '9+' : pendingTasksCount}
                </span>
              )}
            </button>
            <button
              onClick={() => setSidebarTab('calendar')}
              className={`flex-1 py-3 text-sm font-medium transition-colors ${
                sidebarTab === 'calendar'
                  ? 'text-blue-600 border-b-2 border-blue-600 bg-blue-50'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
            >
              📅
            </button>
          </div>

          {/* Sidebar Content */}
          <div className="flex-1 overflow-y-auto p-3">
            {sidebarTab === 'subjects' && (
              <>
                <button
                  onClick={handleAddSubject}
                  className="w-full bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 mb-3 font-medium text-sm"
                >
                  + Add Subject
                </button>
                <SubjectList
                  subjects={subjects}
                  selectedSubject={selectedSubject}
                  onSelectSubject={setSelectedSubject}
                  onEditSubject={handleEditSubject}
                  onDeleteSubject={handleDeleteSubject}
                />
              </>
            )}

            {sidebarTab === 'files' && (
              <>
                {selectedSubject ? (
                  <>
                    <div className="text-xs text-gray-500 mb-3 px-1">
                      Files for: <span className="font-medium text-gray-700">{selectedSubject.subjects.subject_name}</span>
                    </div>
                    <div className="mb-4 p-3 bg-gray-50 rounded-lg">
                      <MaterialUpload
                        userEmail={userEmail}
                        subjectId={selectedSubject.subject_id}
                        userSubjectId={selectedSubject.user_subject_id}
                        topic_id={null}
                        onUploadSuccess={handleUploadSuccess}
                      />
                    </div>
                    {materialsLoading ? (
                      <div className="text-center py-8 text-gray-500 text-sm">Loading...</div>
                    ) : materials.length === 0 ? (
                      <div className="text-center py-8 text-gray-500">
                        <div className="text-2xl mb-2">📁</div>
                        <p className="text-sm">No files uploaded</p>
                      </div>
                    ) : (
                      <div className="space-y-1">
                        {materials.map((material) => (
                          <div
                            key={material.material_id}
                            className="group flex items-center gap-2 p-2 rounded-lg hover:bg-gray-50 transition-colors"
                          >
                            {getStatusDot(material.processing_status)}
                            <div className="flex-1 min-w-0">
                              <div className="text-sm font-medium text-gray-900 truncate" title={material.file_name}>
                                {material.file_name}
                              </div>
                              <div className="text-xs text-gray-500">
                                {formatFileSize(material.file_size)}
                              </div>
                            </div>
                            <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                              <a
                                href={material.storage_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="p-1 text-gray-400 hover:text-blue-600 rounded"
                                title="Download"
                              >
                                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                                </svg>
                              </a>
                              <button
                                onClick={() => handleDeleteMaterial(material.material_id, material.file_name)}
                                disabled={deletingMaterial === material.material_id}
                                className="p-1 text-gray-400 hover:text-red-600 rounded disabled:opacity-50"
                                title="Delete"
                              >
                                {deletingMaterial === material.material_id ? (
                                  <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
                                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                                  </svg>
                                ) : (
                                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                                  </svg>
                                )}
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </>
                ) : (
                  <div className="text-center py-8 text-gray-500 text-sm">
                    Select a subject first
                  </div>
                )}
              </>
            )}

            {sidebarTab === 'tasks' && (
              <>
                <button
                  onClick={handleAddTask}
                  className="w-full bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 mb-3 font-medium text-sm"
                >
                  + Add Task
                </button>
                {tasksLoading ? (
                  <div className="text-center py-8 text-gray-500 text-sm">Loading...</div>
                ) : (
                  <TaskList
                    tasks={tasks}
                    onTaskClick={handleTaskClick}
                    onToggleComplete={handleToggleComplete}
                    onDeleteTask={handleDeleteTask}
                  />
                )}
              </>
            )}

            {sidebarTab === 'calendar' && (
              <>
                <div className="mb-4">
                  <MiniCalendar
                    selectedDate={selectedDate}
                    onDateSelect={setSelectedDate}
                    highlightedDates={getHighlightedDates()}
                  />
                </div>

                {/* Task Stats */}
                <div className="bg-gray-50 rounded-lg p-3 mb-4">
                  <h3 className="font-semibold text-gray-900 mb-3 text-sm">Summary</h3>
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">Total Tasks</span>
                      <span className="font-semibold">{tasks.length}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">Pending</span>
                      <span className="font-semibold text-orange-600">
                        {tasks.filter(t => t.status === 'pending').length}
                      </span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">Completed</span>
                      <span className="font-semibold text-green-600">
                        {tasks.filter(t => t.status === 'completed').length}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Upcoming Tasks */}
                <div className="bg-gray-50 rounded-lg p-3">
                  <h3 className="font-semibold text-gray-900 mb-3 text-sm">Upcoming</h3>
                  <div className="space-y-2">
                    {tasks
                      .filter(t => t.due_date && new Date(t.due_date) >= new Date())
                      .sort((a, b) => new Date(a.due_date!).getTime() - new Date(b.due_date!).getTime())
                      .slice(0, 5)
                      .map(task => (
                        <div
                          key={task.id}
                          onClick={() => handleTaskClick(task)}
                          className="p-2 bg-white hover:bg-gray-100 rounded cursor-pointer border border-gray-200"
                        >
                          <div className="text-sm font-medium text-gray-900 truncate">
                            {task.title}
                          </div>
                          <div className="text-xs text-gray-500">
                            {new Date(task.due_date!).toLocaleDateString()}
                          </div>
                        </div>
                      ))}
                    {tasks.filter(t => t.due_date && new Date(t.due_date) >= new Date()).length === 0 && (
                      <div className="text-sm text-gray-500 text-center py-4">
                        No upcoming tasks
                      </div>
                    )}
                  </div>
                </div>
              </>
            )}
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 flex flex-col overflow-hidden">
          {sidebarTab === 'calendar' ? (
            /* Calendar View */
            <div className="flex-1 overflow-auto p-6 bg-gray-50">
              <Calendar
                tasks={tasks}
                onTaskClick={handleCalendarTaskClick}
                onDateClick={handleCalendarDateClick}
              />
            </div>
          ) : (
            /* Chat View (default) */
            <>
              {selectedSubject ? (
                <>
                  {/* Subject Header */}
                  <div className="p-6 border-b border-gray-200 bg-white">
                    <div className="flex items-center gap-3">
                      <div
                        className="w-4 h-4 rounded-full"
                        style={{ backgroundColor: selectedSubject.colour || '#3B82F6' }}
                      />
                      <h2 className="text-xl font-semibold text-gray-900">
                        {selectedSubject.subjects.subject_name}
                        {selectedSubject.subjects.subject_code && (
                          <span className="text-gray-500 text-base ml-2">
                            ({selectedSubject.subjects.subject_code})
                          </span>
                        )}
                      </h2>
                    </div>
                  </div>

                  {/* Chat Section */}
                  <div className="flex-1 overflow-hidden">
                    <ChatBox 
                      userSubjectId={selectedSubject.user_subject_id}
                      user_email={userEmail}
                    />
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
            </>
          )}
        </main>
      </div>

      {/* Subject Modal */}
      <SubjectModal
        isOpen={isSubjectModalOpen}
        onClose={() => setIsSubjectModalOpen(false)}
        onSubmit={handleSubjectModalSubmit}
        subject={editingSubject}
        userEmail={userEmail}
      />

      {/* Task Modal */}
      <TaskModal
        isOpen={isTaskModalOpen}
        onClose={() => setIsTaskModalOpen(false)}
        onSubmit={handleTaskModalSubmit}
        task={editingTask}
        subjects={subjects}
        userEmail={userEmail}
        prefilledDate={selectedDate}
      />
    </div>
  );
}
