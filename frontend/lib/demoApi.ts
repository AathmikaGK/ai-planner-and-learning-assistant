// In-browser stand-in for the backend, used by the public demo.
// Everything is kept in memory, so reloading the page restores the sample data.
import type {
  Material,
  MaterialUploadResponse,
  Subject,
  SubjectCreateData,
  SubjectUpdateData,
  Task,
  TaskCreateData,
  TaskUpdateData,
} from './api';

const pause = (ms = 150) => new Promise(resolve => setTimeout(resolve, ms));

let lastId = 0;
const newId = () => `demo-${++lastId}`;

// Dates are relative to today, so the sample data never looks out of date.
function dayFromNow(days: number): string {
  const date = new Date();
  date.setDate(date.getDate() + days);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function makeSubject(id: string, name: string, code: string | null, colour: string, difficulty = 3, priority = 3, deadline: string | null = null): Subject {
  return {
    user_subject_id: id,
    subject_id: id,
    difficulty_rating: difficulty,
    priority,
    deadline,
    colour,
    subjects: { subject_id: id, subject_name: name, subject_code: code },
  };
}

function makeMaterial(subjectId: string, file: string, size: number, daysAgo: number) {
  return {
    subjectId,
    material_id: newId(),
    file_name: file,
    storage_url: `/demo/${file}`,
    processing_status: 'processed',
    upload_date: dayFromNow(-daysAgo),
    file_type: 'text/plain',
    file_size: size,
  };
}

let subjects: Subject[] = [
  makeSubject('os', 'Operating Systems', 'COMP301', '#3B82F6', 4, 5, dayFromNow(30)),
  makeSubject('db', 'Database Systems', 'COMP220', '#10B981', 3, 4, dayFromNow(24)),
  makeSubject('stats', 'Statistics', 'STAT210', '#F59E0B', 3, 3, dayFromNow(35)),
];

let materials: (Material & { subjectId: string })[] = [
  makeMaterial('os', 'os-lecture-notes.txt', 1260, 9),
  makeMaterial('os', 'os-course-outline.txt', 309, 9),
  makeMaterial('db', 'database-notes.txt', 794, 6),
  makeMaterial('stats', 'statistics-notes.txt', 778, 4),
];

type StoredTask = Omit<Task, 'subject_name' | 'subject_code' | 'subject_colour' | 'subject_difficulty'>;

function makeTask(data: Omit<TaskCreateData, 'user_email'> & { snippet?: string }): StoredTask {
  const now = new Date().toISOString();
  return {
    id: newId(),
    user_email: 'demo',
    user_subject_id: data.user_subject_id ?? null,
    material_id: null,
    title: data.title,
    description: data.description ?? null,
    due_date: data.due_date ?? null,
    deadline_confidence: data.deadline_confidence ?? 1,
    deadline_source: data.deadline_source ?? 'manual',
    manual_priority: data.manual_priority ?? 3,
    calculated_priority: 0,
    status: 'pending',
    extracted_text_snippet: data.snippet ?? null,
    created_at: now,
    updated_at: now,
    completed_at: null,
  };
}

let tasks: StoredTask[] = [
  makeTask({
    title: 'Scheduling lab report', description: 'Compare round robin and shortest job first.', due_date: dayFromNow(3),
    user_subject_id: 'os', manual_priority: 5, deadline_source: 'extracted', deadline_confidence: 0.95,
    snippet: 'The course has a scheduling lab report worth 20 percent',
  }),
  makeTask({
    title: 'Memory management quiz', due_date: dayFromNow(6), user_subject_id: 'os', manual_priority: 4,
    deadline_source: 'extracted', deadline_confidence: 0.8, snippet: 'a quiz on memory management worth 15 percent',
  }),
  makeTask({ title: 'Normalise the library schema', description: 'Take it to third normal form.', due_date: dayFromNow(1), user_subject_id: 'db', manual_priority: 4 }),
  makeTask({ title: 'Hypothesis testing problem set', due_date: dayFromNow(12), user_subject_id: 'stats', manual_priority: 3 }),
];

// A simple ranking for the demo. The real backend works this out in the database.
function priorityOf(task: StoredTask): number {
  const base = task.manual_priority * 12;
  if (!task.due_date) return base;
  const days = (new Date(`${task.due_date}T23:59:59`).getTime() - Date.now()) / 86400000;
  return Math.min(100, base + Math.max(0, 40 - Math.max(0, days) * 3));
}

function withDetails(task: StoredTask): Task {
  const subject = subjects.find(s => s.user_subject_id === task.user_subject_id);
  return {
    ...task,
    calculated_priority: priorityOf(task),
    subject_name: subject?.subjects.subject_name,
    subject_code: subject?.subjects.subject_code ?? undefined,
    subject_colour: subject?.colour,
    subject_difficulty: subject?.difficulty_rating,
  };
}

function changeTask(taskId: string, changes: Partial<StoredTask>, message: string) {
  const task = tasks.find(t => t.id === taskId);
  if (!task) throw new Error('Task not found');
  Object.assign(task, changes, { updated_at: new Date().toISOString() });
  return { message, task: withDetails(task) };
}

export const demoSubjectsApi = {
  getAll: async (): Promise<Subject[]> => {
    await pause();
    return [...subjects];
  },
  create: async (data: SubjectCreateData) => {
    await pause();
    const subject = makeSubject(
      newId(), data.subject_name, data.subject_code ?? null, data.colour ?? '#3B82F6',
      data.difficulty_rating, data.priority, data.deadline ?? null
    );
    subjects = [...subjects, subject];
    return subject;
  },
  update: async (userSubjectId: string, data: SubjectUpdateData) => {
    await pause();
    const { subject_name, subject_code, ...rest } = data;
    subjects = subjects.map(s => s.user_subject_id !== userSubjectId ? s : {
      ...s,
      ...rest,
      subjects: {
        ...s.subjects,
        subject_name: subject_name ?? s.subjects.subject_name,
        subject_code: subject_code === undefined ? s.subjects.subject_code : subject_code,
      },
    });
    return { message: 'Subject updated' };
  },
  delete: async (userSubjectId: string) => {
    await pause();
    subjects = subjects.filter(s => s.user_subject_id !== userSubjectId);
    materials = materials.filter(m => m.subjectId !== userSubjectId);
    tasks = tasks.filter(t => t.user_subject_id !== userSubjectId);
    return { message: 'Subject deleted' };
  },
};

export const demoMaterialsApi = {
  upload: async (): Promise<MaterialUploadResponse> => {
    throw new Error('Uploading is turned off in this demo. The full app on GitHub accepts your own files.');
  },
  getBySubject: async (userSubjectId: string): Promise<Material[]> => {
    await pause();
    return materials.filter(m => m.subjectId === userSubjectId);
  },
  delete: async (materialId: string): Promise<void> => {
    await pause();
    materials = materials.filter(m => m.material_id !== materialId);
  },
};

const PREPARED: Record<string, { question: string; file: string; answer: string }[]> = {
  os: [
    {
      question: 'What conditions cause a deadlock?',
      file: 'os-lecture-notes.txt',
      answer: 'Four conditions must hold at the same time:\n\n1. Mutual exclusion\n2. Hold and wait\n3. No preemption\n4. Circular wait\n\nPreventing any one of them prevents deadlock. For example, acquiring locks in one agreed order removes circular wait.',
    },
    {
      question: 'How does the quantum affect round robin?',
      file: 'os-lecture-notes.txt',
      answer: 'A short quantum makes the system feel responsive, but more time goes on context switches. A long quantum makes round robin behave like first come, first served.',
    },
    {
      question: 'How is this course assessed?',
      file: 'os-course-outline.txt',
      answer: 'There are three parts:\n\n- Scheduling lab report: 20%\n- Memory management quiz: 15%\n- Final exam: 65%',
    },
  ],
  db: [
    {
      question: 'What does ACID stand for?',
      file: 'database-notes.txt',
      answer: 'Atomicity, consistency, isolation and durability. Atomicity means a transaction happens completely or not at all. Durability means committed changes survive a crash.',
    },
    {
      question: 'Why not index every column?',
      file: 'database-notes.txt',
      answer: 'Indexes speed up lookups and range queries, but each one has to be updated on every insert. Too many indexes slow down writes.',
    },
  ],
  stats: [
    {
      question: 'What does a p-value mean?',
      file: 'statistics-notes.txt',
      answer: 'It is the probability of a result at least as extreme as the one observed, assuming the null hypothesis is true. It is not the probability that the null hypothesis is true.',
    },
    {
      question: 'What is the difference between type I and type II errors?',
      file: 'statistics-notes.txt',
      answer: 'A type I error rejects a null hypothesis that is true. A type II error fails to reject one that is false. A larger sample reduces the chance of a type II error at the same significance level.',
    },
  ],
};

export const demoQuestions = (userSubjectId: string): string[] =>
  (PREPARED[userSubjectId] ?? []).map(p => p.question);

const COMMON = new Set('the and for are was what why how who when does did this that with from which can you your explain tell about mean between difference have has not into its'.split(' '));

function keywords(text: string): string[] {
  const words = text.toLowerCase().match(/[a-z0-9]{3,}/g) ?? [];
  return [...new Set(words.filter(w => !COMMON.has(w)).map(w => w.replace(/s$/, '')))];
}

async function closestPassage(userSubjectId: string, question: string) {
  const wanted = keywords(question);
  let best: { score: number; text: string; file: string } | null = null;
  for (const material of materials.filter(m => m.subjectId === userSubjectId)) {
    const response = await fetch(material.storage_url);
    if (!response.ok) continue;
    for (const passage of (await response.text()).split(/\r?\n\r?\n/)) {
      const words = new Set(keywords(passage));
      const heading = new Set(keywords(passage.split('.')[0]));
      let score = wanted.reduce((sum, w) => sum + (words.has(w) ? 1 : 0) + (heading.has(w) ? 1 : 0), 0);
      // A sentence that opens with the words asked about usually defines them.
      const defines = passage.split(/\.\s+/).slice(1).some(s => keywords(s).slice(0, wanted.length).join(' ') === wanted.join(' '));
      if (wanted.length > 0 && defines) score += 3;
      if (score > (best?.score ?? 0)) best = { score, text: passage.trim(), file: material.file_name };
    }
  }
  return best;
}

export const demoChatApi = {
  ask: async (userSubjectId: string, question: string) => {
    await pause(600);
    const files = materials.filter(m => m.subjectId === userSubjectId).map(m => m.file_name);
    if (files.length === 0) {
      return { answer: 'This subject has no files. Choose one of the sample subjects to try the chat.' };
    }
    const normal = (text: string) => text.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    const prepared = PREPARED[userSubjectId]?.find(p => normal(p.question) === normal(question) && files.includes(p.file));
    if (prepared) return { answer: `${prepared.answer}\n\nSource: ${prepared.file}` };

    const passage = await closestPassage(userSubjectId, question);
    if (!passage) {
      return { answer: "I couldn't find that in the sample notes. No AI model runs in this demo, so try one of the suggested questions." };
    }
    return { answer: `No AI model runs in this demo. This is the closest passage in the sample notes:\n\n${passage.text}\n\nSource: ${passage.file}` };
  },
};

const NO_DEPENDENCIES = 'Task dependencies are not part of this demo.';

export const demoTasksApi = {
  getAll: async (_userEmail: string, status?: string, subjectId?: string): Promise<Task[]> => {
    await pause();
    return tasks
      .filter(t => (!status || t.status === status) && (!subjectId || t.user_subject_id === subjectId))
      .map(withDetails)
      .sort((a, b) => b.calculated_priority - a.calculated_priority);
  },
  get: async (taskId: string): Promise<Task> => {
    const task = tasks.find(t => t.id === taskId);
    if (!task) throw new Error('Task not found');
    return withDetails(task);
  },
  create: async (data: TaskCreateData): Promise<{ message: string; task: Task }> => {
    await pause();
    const task = makeTask(data);
    tasks = [...tasks, task];
    return { message: 'Task created', task: withDetails(task) };
  },
  update: async (taskId: string, data: TaskUpdateData): Promise<{ message: string; task: Task }> => {
    await pause();
    const changes = Object.fromEntries(Object.entries(data).filter(([, value]) => value !== undefined));
    return changeTask(taskId, changes, 'Task updated');
  },
  delete: async (taskId: string): Promise<void> => {
    await pause();
    tasks = tasks.filter(t => t.id !== taskId);
  },
  complete: async (taskId: string): Promise<{ message: string; task: Task }> => {
    await pause();
    return changeTask(taskId, { status: 'completed', completed_at: new Date().toISOString() }, 'Task completed');
  },
  uncomplete: async (taskId: string): Promise<{ message: string; task: Task }> => {
    await pause();
    return changeTask(taskId, { status: 'pending', completed_at: null }, 'Task reopened');
  },
  addDependency: async (): Promise<void> => {
    throw new Error(NO_DEPENDENCIES);
  },
  removeDependency: async (): Promise<void> => {
    throw new Error(NO_DEPENDENCIES);
  },
  getDependencies: async () => ({ depends_on: [], blocks: [] }),
  recalculatePriorities: async (): Promise<{ message: string; count: number }> => ({
    message: 'Priorities are up to date',
    count: tasks.length,
  }),
};
