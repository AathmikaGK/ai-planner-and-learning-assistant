# AI-Powered Learning Assistant

Upload course material, ask questions, and get answers from the relevant section instead of searching long PDFs by hand.

## Screenshots

Screenshots use sample data.

**Tasks with subject colours and priorities, beside the chat**

![Tasks with subject colours and priorities, beside the chat](docs/screenshots/learning-assistant-home.png)

**Answers from your own study notes**

![Answers from your own study notes](docs/screenshots/chat.png)

**Subjects**

![Subjects](docs/screenshots/subjects.png)

**Uploaded files**

![Uploaded files](docs/screenshots/files.png)

## Demo

![Demo](docs/screenshots/demo.gif)

[Download the video (MP4)](docs/screenshots/demo.mp4)

## Features

- Organise study by subject, with difficulty, priority and deadline
- Upload material and chat with it using retrieval-augmented generation (RAG)
- Track tasks per subject

## Built with

TypeScript, Next.js, Python, FastAPI, LangChain, Gemini, Supabase (pgvector), Docker

## Run locally

You need Node.js and Python 3.

```bash
cp .env.example .env    # optional: SUPABASE_URL, SUPABASE_KEY, GOOGLE_API_KEY
```

Without `SUPABASE_URL`, data and uploads are saved locally under `backend/data/`. Without `GOOGLE_API_KEY`, chat returns the closest matching passages instead of an AI answer, and deadlines are not extracted. With Supabase, create the tables with `backend/app/services/tables.sql`.

Run the tests with `cd backend && pytest`.

Backend:

```bash
cd backend
pip install -r requirements.txt
python main.py
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Or run both with Docker: `make dev`.
