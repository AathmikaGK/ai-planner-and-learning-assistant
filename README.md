# AI-Powered Learning Assistant

Upload course material, ask questions, and get answers from the relevant section instead of searching long PDFs by hand.

![Home screen](docs/screenshots/learning-assistant-home.png)

<img src="docs/screenshots/learning-assistant-new-subject.png" alt="Create subject form" width="420">

## Features

- Organise study by subject, with difficulty, priority and deadline
- Upload material and chat with it using retrieval-augmented generation (RAG)
- Track tasks per subject

## Built with

TypeScript, Next.js, Python, FastAPI, LangChain, Gemini, Supabase (pgvector), Docker

## Run locally

You need Node.js, Python 3, a Supabase project and a Google API key.

```bash
cp .env.example .env    # add SUPABASE_URL, SUPABASE_KEY, GOOGLE_API_KEY
```

Create the database tables with `backend/app/services/tables.sql`.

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
