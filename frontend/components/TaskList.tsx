'use client';

import { useState } from 'react';
import { Task } from '@/lib/api';

interface TaskListProps {
  tasks: Task[];
  onTaskClick: (task: Task) => void;
  onToggleComplete: (task: Task) => void;
  onDeleteTask: (task: Task) => void;
}

// Helper to categorize tasks by deadline
function categorizeTask(task: Task): 'overdue' | 'today' | 'week' | 'later' | 'no-date' {
  if (!task.due_date) return 'no-date';

  const today = new Date();
  today.setHours(0, 0, 0, 0);

  const dueDate = new Date(task.due_date);
  dueDate.setHours(0, 0, 0, 0);

  const diffDays = Math.ceil((dueDate.getTime() - today.getTime()) / (1000 * 60 * 60 * 24));

  if (diffDays < 0) return 'overdue';
  if (diffDays === 0) return 'today';
  if (diffDays <= 7) return 'week';
  return 'later';
}

// Format date for display
function formatDate(dateStr: string | null): string {
  if (!dateStr) return 'No date';
  const date = new Date(dateStr);
  const today = new Date();
  const tomorrow = new Date(today);
  tomorrow.setDate(tomorrow.getDate() + 1);

  if (date.toDateString() === today.toDateString()) return 'Today';
  if (date.toDateString() === tomorrow.toDateString()) return 'Tomorrow';

  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

// Get priority color
function getPriorityColor(priority: number): string {
  if (priority >= 80) return 'text-red-600';
  if (priority >= 60) return 'text-orange-500';
  if (priority >= 40) return 'text-yellow-600';
  return 'text-gray-500';
}

// Get confidence badge
function ConfidenceBadge({ confidence, source }: { confidence: number; source: string }) {
  if (source === 'manual') return null;

  const percentage = Math.round(confidence * 100);
  let bgColor = 'bg-green-100 text-green-700';
  if (confidence < 0.6) bgColor = 'bg-yellow-100 text-yellow-700';
  if (confidence < 0.4) bgColor = 'bg-red-100 text-red-700';

  return (
    <span className={`text-xs px-1.5 py-0.5 rounded ${bgColor}`} title="AI extraction confidence">
      {percentage}%
    </span>
  );
}

export default function TaskList({
  tasks,
  onTaskClick,
  onToggleComplete,
  onDeleteTask
}: TaskListProps) {
  const [expandedSections, setExpandedSections] = useState<Set<string>>(
    new Set(['overdue', 'today', 'week'])
  );

  // Group tasks by category
  const grouped = tasks.reduce((acc, task) => {
    // Skip completed tasks in main view
    if (task.status === 'completed') {
      acc.completed = acc.completed || [];
      acc.completed.push(task);
    } else {
      const category = categorizeTask(task);
      acc[category] = acc[category] || [];
      acc[category].push(task);
    }
    return acc;
  }, {} as Record<string, Task[]>);

  const toggleSection = (section: string) => {
    const newExpanded = new Set(expandedSections);
    if (newExpanded.has(section)) {
      newExpanded.delete(section);
    } else {
      newExpanded.add(section);
    }
    setExpandedSections(newExpanded);
  };

  const sections = [
    { key: 'overdue', label: 'Overdue', color: 'text-red-600', bgColor: 'bg-red-50' },
    { key: 'today', label: 'Today', color: 'text-orange-600', bgColor: 'bg-orange-50' },
    { key: 'week', label: 'This Week', color: 'text-blue-600', bgColor: 'bg-blue-50' },
    { key: 'later', label: 'Later', color: 'text-gray-600', bgColor: 'bg-gray-50' },
    { key: 'no-date', label: 'No Date', color: 'text-gray-400', bgColor: 'bg-gray-50' },
    { key: 'completed', label: 'Completed', color: 'text-green-600', bgColor: 'bg-green-50' },
  ];

  const renderTask = (task: Task) => (
    <div
      key={task.id}
      className={`group flex items-start gap-2 p-2 rounded-lg hover:bg-gray-50 transition-colors ${
        task.status === 'completed' ? 'opacity-60' : ''
      }`}
    >
      {/* Checkbox */}
      <button
        onClick={(e) => {
          e.stopPropagation();
          onToggleComplete(task);
        }}
        className={`mt-0.5 w-4 h-4 rounded border flex-shrink-0 flex items-center justify-center transition-colors ${
          task.status === 'completed'
            ? 'bg-green-500 border-green-500 text-white'
            : 'border-gray-300 hover:border-blue-500'
        }`}
      >
        {task.status === 'completed' && (
          <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
          </svg>
        )}
      </button>

      {/* Task content */}
      <div
        className="flex-1 min-w-0 cursor-pointer"
        onClick={() => onTaskClick(task)}
      >
        <div className="flex items-center gap-2">
          <span className={`text-sm font-medium truncate ${
            task.status === 'completed' ? 'line-through text-gray-400' : 'text-gray-900'
          }`}>
            {task.title}
          </span>
          <ConfidenceBadge
            confidence={task.deadline_confidence}
            source={task.deadline_source}
          />
        </div>

        <div className="flex items-center gap-2 mt-0.5">
          {/* Subject color dot */}
          {task.subject_colour && (
            <div
              className="w-2 h-2 rounded-full flex-shrink-0"
              style={{ backgroundColor: task.subject_colour }}
              title={task.subject_name || undefined}
            />
          )}

          {/* Due date */}
          <span className={`text-xs ${
            categorizeTask(task) === 'overdue' ? 'text-red-600 font-medium' : 'text-gray-500'
          }`}>
            {formatDate(task.due_date)}
          </span>

          {/* Priority indicator */}
          <span className={`text-xs font-medium ${getPriorityColor(task.calculated_priority)}`}>
            P{Math.round(task.calculated_priority)}
          </span>

          {/* Blocking indicator */}
          {task.blocks_count && task.blocks_count > 0 && (
            <span className="text-xs bg-purple-100 text-purple-700 px-1 rounded" title={`Blocks ${task.blocks_count} other tasks`}>
              Blocks {task.blocks_count}
            </span>
          )}
        </div>
      </div>

      {/* Delete button */}
      <button
        onClick={(e) => {
          e.stopPropagation();
          onDeleteTask(task);
        }}
        className="p-1 text-gray-400 hover:text-red-500 md:opacity-0 md:group-hover:opacity-100 focus-within:opacity-100 focus:opacity-100 transition-opacity"
        title="Delete task"
      >
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
        </svg>
      </button>
    </div>
  );

  if (tasks.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        <div className="text-3xl mb-2">&#x2713;</div>
        <p className="text-sm font-medium">No tasks yet!</p>
        <p className="text-xs mt-1">Upload documents to auto-extract deadlines</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {sections.map(({ key, label, color, bgColor }) => {
        const sectionTasks = grouped[key];
        if (!sectionTasks || sectionTasks.length === 0) return null;

        const isExpanded = expandedSections.has(key);

        return (
          <div key={key}>
            {/* Section header */}
            <button
              onClick={() => toggleSection(key)}
              className={`w-full flex items-center justify-between px-2 py-1.5 rounded ${bgColor} ${color} text-xs font-semibold uppercase tracking-wide`}
            >
              <span>{label} ({sectionTasks.length})</span>
              <svg
                className={`w-4 h-4 transition-transform ${isExpanded ? 'rotate-180' : ''}`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>

            {/* Tasks */}
            {isExpanded && (
              <div className="mt-1 space-y-0.5">
                {sectionTasks.map(renderTask)}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
