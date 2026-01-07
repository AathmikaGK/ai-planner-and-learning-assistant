from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.services.database import supabase
from dotenv import load_dotenv
from app.routes.upload import router as upload

load_dotenv
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", # Next.js dev server
        "https://your-vercel-app.vercel.app" ] # Production, 
    allow_credentials=True,
    allow_methods=["*"]
)
# Include routers
app.include_router(upload.router, prefix="/api")
app.include_router(subjects.router, prefix="/api")
app.include_router(chat.router, prefix="/api")

@app.get("/")
def read_root():
    return {"message": "AI Planner Backend is running!"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/check-db")
async def check_db():
    # Query the "users" table just like your frontend did
    response = supabase.table("users").select("*").execute()
    return {"data": response.data}
"""
@app.get("/user-profile")
def upload():
    return {"user": "returns {username} {user_email} {subjects} {streaks} {exam_readiness_score} {total_study_hours_per_day} {total_study_hours_per_week} {avalibility}"}

@app.get("/user_subjects")
def upload():
    return {"subjects": "returns {subject_name} {subject_colour} {difficulty} {topics} {material_id} {total_study_hours_per_day} {total_study_hours_per_week} {avalibility}"}

@app.get("/upload")
def upload():
    reponse = supabase.table("materials").insert("material_id")
    return {"status": "uploaded successfully"}

@app.get("/summarise")
def summarise():
    return {"summary": "Here is the summary of the uploaded file"}

@app.get("/practice_questions")
def practice_questions():
    return {"Practice questions": "Here are the practice questions"}

@app.get("/planner")
def planner():
    return {"status": "Your planner has been created successfully"}

@app.get("/daily_streaks")
def daily_streaks():
    return {"streaks": "Calculated based on attempting practice questions each day"}

@app.get("/upload_history")
def upload_history():
    return {"status": "fetching"}

@app.get("/practice_question_performance_history")
def practice_question_performance_history():
    return {"status": "To calculate exam readiness score"}

"""