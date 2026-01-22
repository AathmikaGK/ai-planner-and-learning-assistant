'use client';

import { useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';

interface MiniCalendarProps {
  selectedDate?: Date;
  onDateSelect?: (date: Date) => void;
  highlightedDates?: Date[];  // Dates with tasks
}

export default function MiniCalendar({ 
  selectedDate, 
  onDateSelect,
  highlightedDates = [] 
}: MiniCalendarProps) {
  const [currentDate, setCurrentDate] = useState(selectedDate || new Date());

  const firstDayOfMonth = new Date(currentDate.getFullYear(), currentDate.getMonth(), 1);
  const lastDayOfMonth = new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 0);
  const daysInMonth = lastDayOfMonth.getDate();
  const startingDayOfWeek = firstDayOfMonth.getDay();

  const calendarDays = [];
  for (let i = 0; i < startingDayOfWeek; i++) {
    calendarDays.push(null);
  }
  for (let day = 1; day <= daysInMonth; day++) {
    calendarDays.push(day);
  }

  const isHighlighted = (day: number) => {
    const date = new Date(currentDate.getFullYear(), currentDate.getMonth(), day);
    return highlightedDates.some(
      d => d.toDateString() === date.toDateString()
    );
  };

  const isSelected = (day: number) => {
    if (!selectedDate) return false;
    const date = new Date(currentDate.getFullYear(), currentDate.getMonth(), day);
    return date.toDateString() === selectedDate.toDateString();
  };

  const isToday = (day: number) => {
    const today = new Date();
    return (
      day === today.getDate() &&
      currentDate.getMonth() === today.getMonth() &&
      currentDate.getFullYear() === today.getFullYear()
    );
  };

  const monthYear = currentDate.toLocaleDateString('en-US', { 
    month: 'short', 
    year: 'numeric' 
  });

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-semibold text-gray-900">{monthYear}</span>
        <div className="flex gap-1">
          <button
            onClick={() => setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() - 1))}
            className="p-1 hover:bg-gray-100 rounded"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <button
            onClick={() => setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() + 1))}
            className="p-1 hover:bg-gray-100 rounded"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Calendar Grid */}
      <div className="grid grid-cols-7 gap-1">
        {['S', 'M', 'T', 'W', 'T', 'F', 'S'].map((day, i) => (
          <div key={i} className="text-center text-xs font-medium text-gray-500 pb-1">
            {day}
          </div>
        ))}

        {calendarDays.map((day, index) => (
          <button
            key={index}
            onClick={() => {
              if (day && onDateSelect) {
                const date = new Date(currentDate.getFullYear(), currentDate.getMonth(), day);
                onDateSelect(date);
              }
            }}
            disabled={!day}
            className={`
              aspect-square text-sm rounded-lg
              ${!day ? 'invisible' : ''}
              ${isSelected(day || 0) ? 'bg-blue-600 text-white font-semibold' : ''}
              ${isToday(day || 0) && !isSelected(day || 0) ? 'ring-2 ring-blue-500 font-semibold' : ''}
              ${isHighlighted(day || 0) && !isSelected(day || 0) && !isToday(day || 0) ? 'bg-blue-50 text-blue-700 font-medium' : ''}
              ${!isSelected(day || 0) && !isToday(day || 0) && !isHighlighted(day || 0) ? 'hover:bg-gray-100 text-gray-700' : ''}
              transition-colors
            `}
          >
            {day}
          </button>
        ))}
      </div>
    </div>
  );
}
