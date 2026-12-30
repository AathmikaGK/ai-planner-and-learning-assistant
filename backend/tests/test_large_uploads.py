"""Long documents must be embedded within Google's limits, without blocking the server."""
import asyncio
import time

import httpx
import pytest
from google.genai.errors import ClientError, ServerError
from langchain_google_genai._common import GoogleGenerativeAIError

from app.routes import upload
from app.services import embedding_batches as eb
from app.services.local_db import LocalDB
from app.tools import chat_RAG_tool


def google_error(code, quota="EmbedContentRequestsPerMinutePerUserPerProjectPerModel-FreeTier"):
    """The same shape LangChain raises: its own error, caused by Google's."""
    details = {"error": {"code": code, "status": "X", "message": "m", "details": [
        {"violations": [{"quotaId": quota}]}, {"retryDelay": "34s"}]}}
    cause = (ServerError if code >= 500 else ClientError)(code, details)
    error = GoogleGenerativeAIError(f"Error embedding content: {cause}")
    error.__cause__ = cause
    return error


@pytest.fixture
def sleeps(monkeypatch):
    """Skip the waits, record them, and move the clock forward instead."""
    waits, clock = [], [1000.0]

    async def sleep(seconds):
        waits.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr(eb.asyncio, "sleep", sleep)
    monkeypatch.setattr(eb.time, "monotonic", lambda: clock[0])
    waits_clock = type("Waits", (list,), {})(waits)
    waits_clock.all, waits_clock.now = waits, lambda: clock[0]
    return waits_clock


async def test_480_chunks_stay_under_the_limit(sleeps):
    sent, progress = [], []

    def embed(batch):
        sent.append((sleeps.now(), len(batch)))
        return [[float(text)] for text in batch]

    async def on_progress(done, total):
        progress.append((done, total))

    vectors = await eb.embed_in_batches(embed, [str(i) for i in range(480)], on_progress, eb.RateLimiter(90))

    assert vectors == [[float(i)] for i in range(480)]
    assert progress[-1] == (480, 480) and len(progress) == 16
    for start, _ in sent:
        assert sum(n for t, n in sent if start <= t < start + 60) <= 90
    assert sent[-1][0] - sent[0][0] < 330


@pytest.mark.parametrize("error", [google_error(429), google_error(503), httpx.ConnectError("down")])
async def test_temporary_errors_are_retried(sleeps, error):
    answers = [error, error, [[1.0]]]

    def embed(batch):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    assert await eb.embed_in_batches(embed, ["a"], limiter=eb.RateLimiter(90)) == [[1.0]]
    if isinstance(error, GoogleGenerativeAIError):
        assert min(sleeps.all) >= 34  # the delay Google asked for


@pytest.mark.parametrize("error, message, calls", [
    (google_error(429), "still reached after several retries", eb.MAX_ATTEMPTS),
    (google_error(429, "EmbedContentRequestsPerDayPerUserPerProjectPerModel-FreeTier"), "daily", 1),
    (google_error(403), "rejected the API key", 1),
    (google_error(400), r"error \(400\)", 1),
])
async def test_lasting_errors_are_explained(sleeps, error, message, calls):
    seen = []

    def embed(batch):
        seen.append(batch)
        raise error

    with pytest.raises(eb.IndexingError, match=message):
        await eb.embed_in_batches(embed, ["a"], limiter=eb.RateLimiter(90))
    assert len(seen) == calls


class FakeEmbeddings:
    def __init__(self, embed):
        self.embed_documents = embed


@pytest.fixture
def material(tmp_path, monkeypatch):
    """A material in its own database, with uploads pointed at it."""
    db = LocalDB(tmp_path / "planner.db")
    monkeypatch.setattr(upload, "supabase", db)
    monkeypatch.setattr(chat_RAG_tool, "IS_LOCAL", True)
    monkeypatch.setattr(chat_RAG_tool.rag_service, "supabase", db)
    monkeypatch.setattr(upload.deadline_service, "llm", None)
    monkeypatch.setattr(eb, "rate_limiter", eb.RateLimiter(100000))
    row = db.table("materials").insert({
        "user_subject_id": "us", "processing_status": "processing", "metadata": {"storage_path": "a/b.pdf"},
    }).execute().data[0]

    async def process(embed, text="word " * 40000):
        monkeypatch.setattr(chat_RAG_tool.rag_service, "embeddings", FakeEmbeddings(embed))
        await upload.process_material_background(row["material_id"], text, {"user_subject_id": "us"})

    process.db, process.id = db, row["material_id"]
    process.row = lambda: next(iter(db.rows("materials")), None)
    return process


async def test_server_answers_while_indexing(material):
    def slow_embed(batch):
        time.sleep(0.1)
        return [[1.0]] * len(batch)

    job = asyncio.create_task(material(slow_embed))
    longest, seen = 0, set()
    while not job.done():
        started = time.monotonic()
        rows = (await upload.get_materials("us"))["materials"]
        await asyncio.sleep(0.01)
        longest = max(longest, time.monotonic() - started)
        seen.add(rows[0]["metadata"].get("chunks_indexed"))
    await job

    assert longest < 0.09, "the event loop was blocked"
    assert len(seen) > 3, "progress was not visible while indexing"
    row = material.row()
    assert row["processing_status"] == "processed"
    assert row["metadata"]["storage_path"] == "a/b.pdf"
    assert len(material.db.rows("material_embeddings")) == row["metadata"]["chunks_total"] > 200


async def test_failure_is_reported_and_stores_nothing(material):
    calls = []

    def embed(batch):
        calls.append(batch)
        if len(calls) == 3:
            raise google_error(403)
        return [[1.0]] * len(batch)

    await material(embed)
    assert material.row()["processing_status"] == "failed"
    assert "rejected the API key" in material.row()["metadata"]["error"]
    assert material.db.rows("material_embeddings") == []


async def test_deleting_the_file_stops_indexing(material):
    calls = []

    def embed(batch):
        calls.append(batch)
        material.db.table("materials").delete().eq("material_id", material.id).execute()
        return [[1.0]] * len(batch)

    await material(embed)
    assert len(calls) == 1
    assert material.row() is None and material.db.rows("material_embeddings") == []
