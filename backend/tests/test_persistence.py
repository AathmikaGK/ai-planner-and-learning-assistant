"""Data written through the API must still be there after the backend restarts."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
EMAIL = "persist@example.test"


def run(db_path, code):
    """Run code in a fresh backend process, like a restarted server."""
    env = {"PATH": os.environ["PATH"], "LOCAL_DB_PATH": str(db_path), "SUPABASE_URL": "", "GOOGLE_API_KEY": ""}
    setup = "from fastapi.testclient import TestClient\nfrom main import app\nclient = TestClient(app)\nEMAIL = %r\n" % EMAIL
    result = subprocess.run([sys.executable, "-c", setup + code], cwd=BACKEND, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "planner.db"


def test_subjects_tasks_and_materials_survive_restart(db_path):
    run(db_path, """
s = client.post("/api/subjects/", json={"user_email": EMAIL, "subject_name": "Algorithms", "deadline": "2027-03-01"}).json()
for title in ("Read notes", "Submit report"):
    assert client.post("/api/tasks/", json={"user_email": EMAIL, "title": title, "user_subject_id": s["user_subject_id"], "due_date": "2027-02-01"}).status_code == 200
r = client.post("/api/upload/material", data={"user_email": EMAIL, "subject_id": s["subject_id"]},
                files={"file": ("notes.txt", b"Binary search halves the sorted range on every step.", "text/plain")})
assert r.status_code == 200, r.text
print("ok")
""")

    run(db_path, """
subjects = client.get("/api/subjects/" + EMAIL).json()["subjects"]
assert [s["subjects"]["subject_name"] for s in subjects] == ["Algorithms"]
link = subjects[0]["user_subject_id"]
tasks = client.get("/api/tasks/" + EMAIL).json()
assert sorted(t["title"] for t in tasks) == ["Read notes", "Submit report"]
assert tasks[0]["subject_name"] == "Algorithms"
material = client.get("/api/upload/materials/" + link).json()["materials"][0]
assert material["processing_status"] == "processed", material
assert client.get(material["storage_url"].replace("http://localhost:8000", "")).content.startswith(b"Binary search")
answer = client.post("/api/chat/ask", json={"user_subject_id": link, "question": "How does binary search work?"}).json()["answer"]
assert "halves the sorted range" in answer
first, second = [t["id"] for t in tasks]
assert client.post("/api/tasks/%s/complete" % first).status_code == 200
assert client.post("/api/tasks/%s/dependencies?depends_on_task_id=%s" % (second, first)).status_code == 200
print("ok")
""")

    run(db_path, """
tasks = client.get("/api/tasks/" + EMAIL).json()
assert sorted(t["status"] for t in tasks) == ["completed", "pending"]
pending = next(t for t in tasks if t["status"] == "pending")
assert len(client.get("/api/tasks/%s/dependencies" % pending["id"]).json()["depends_on"]) == 1
link = client.get("/api/subjects/" + EMAIL).json()["subjects"][0]["user_subject_id"]
assert client.delete("/api/subjects/user-subject/" + link).status_code == 200
print("ok")
""")

    run(db_path, """
from app.services.database import supabase
assert client.get("/api/subjects/" + EMAIL).json()["subjects"] == []
assert supabase.rows("materials") == [] and supabase.rows("material_embeddings") == []
print("ok")
""")


def test_uploaded_file_route_stays_inside_storage(db_path):
    run(db_path, """
for bad in ("/files/..%2Fplanner.db", "/files/%2e%2e/planner.db", "/files/missing.txt"):
    assert client.get(bad).status_code == 404, bad
print("ok")
""")
