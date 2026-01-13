import { Subject } from '../lib/api';

interface SubjectListProps {
  subjects: Subject[];
  selectedSubject: Subject | null;
  onSelectSubject: (subject: Subject) => void;
}

export default function SubjectList({ 
  subjects, 
  selectedSubject, 
  onSelectSubject 
}: SubjectListProps) {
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
          <button
            key={subject.user_subject_id}
            onClick={() => onSelectSubject(subject)}
            className={`w-full text-left px-4 py-3 rounded-lg transition-colors ${
              selectedSubject?.user_subject_id === subject.user_subject_id
                ? 'bg-blue-50 text-blue-700 font-medium'
                : 'hover:bg-gray-100 text-gray-700'
            }`}
          >
            <div className="font-medium">{subject.subjects.subject_name}</div>
            {subject.subjects.subject_code && (
              <div className="text-sm text-gray-500">
                {subject.subjects.subject_code}
              </div>
            )}
          </button>
        ))
      )}
    </div>
  );
}