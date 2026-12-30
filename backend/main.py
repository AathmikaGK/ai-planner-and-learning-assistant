from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.services.database import supabase, IS_LOCAL
from fastapi.responses import FileResponse
from fastapi import HTTPException
from dotenv import load_dotenv
import os
from app.routes.upload import router as upload_router
from app.routes.subjects import router as subjects_router
from app.routes.chat import router as chat_router
from app.routes.tasks import router as tasks_router

load_dotenv()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", 
                "https://your-vercel-app.vercel.app",
                "https://aiplannerandlearningassistant.vercel.app",
                "https://ai-planner-and-learning-git-93cc13-aathmikas-projects-493e6003.vercel.app",
                "https://ai-planner-and-learning-assistant-amqauyfk1.vercel.app"],
    allow_origin_regex=r"http://localhost:\d+" if IS_LOCAL else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
# Include routers
app.include_router(upload_router, prefix="/api")
app.include_router(subjects_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")

if IS_LOCAL:
    @app.get("/files/{name:path}")
    def local_file(name: str):
        try:
            path = supabase.storage.path_for(name)
        except ValueError:
            raise HTTPException(status_code=404)
        if not path.is_file():
            raise HTTPException(status_code=404)
        # Always a download, so an uploaded file is never rendered by the browser.
        return FileResponse(path, filename=path.name)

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

# Railway deployment
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))  
    uvicorn.run(app, host="0.0.0.0", port=port)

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