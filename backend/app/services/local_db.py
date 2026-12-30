"""SQLite stand-in for the parts of the Supabase client this backend uses.

Used only when SUPABASE_URL is not set. Rows are stored as JSON documents.
"""
import json
import math
import re
import sqlite3
import threading
import uuid
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

PRIMARY_KEYS = {
    "users": "user_email",
    "subjects": "subject_id",
    "user_subjects": "user_subject_id",
    "topics": "topic_id",
    "materials": "material_id",
    "material_embeddings": "id",
    "tasks": "id",
    "task_dependencies": "id",
}


class LocalDB:
    def __init__(self, path, base_url="http://localhost:8000"):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS rows (tbl TEXT, id TEXT, data TEXT, PRIMARY KEY (tbl, id))")
        self.storage = LocalStorage(path.parent / "files", base_url)

    def table(self, name):
        return Query(self, name)

    def rows(self, tbl):
        if tbl == "tasks_with_details":
            return [self._with_details(t) for t in self.rows("tasks")]
        if tbl not in PRIMARY_KEYS:
            raise ValueError("Unknown table: %s" % tbl)
        with self.lock:
            found = self.conn.execute("SELECT data FROM rows WHERE tbl = ? ORDER BY rowid", (tbl,)).fetchall()
        return [json.loads(r[0]) for r in found]

    def put(self, tbl, row):
        with self.lock:
            self.conn.execute(
                "INSERT INTO rows VALUES (?, ?, ?) ON CONFLICT (tbl, id) DO UPDATE SET data = excluded.data",
                (tbl, str(row[PRIMARY_KEYS[tbl]]), json.dumps(row, default=str)),
            )
            self.conn.commit()

    def remove(self, tbl, row):
        with self.lock:
            self.conn.execute("DELETE FROM rows WHERE tbl = ? AND id = ?", (tbl, str(row[PRIMARY_KEYS[tbl]])))
            self.conn.commit()
        if tbl == "materials":
            for chunk in self.rows("material_embeddings"):
                if chunk["material_id"] == row["material_id"]:
                    self.remove("material_embeddings", chunk)

    def _with_details(self, task):
        link = next((u for u in self.rows("user_subjects") if u["user_subject_id"] == task.get("user_subject_id")), {})
        subject = next((s for s in self.rows("subjects") if s["subject_id"] == link.get("subject_id")), {})
        return {
            **task,
            "subject_name": subject.get("subject_name"),
            "subject_code": subject.get("subject_code"),
            "subject_difficulty": link.get("difficulty_rating"),
            "subject_colour": link.get("colour"),
        }

    # Retrieval for the chat feature
    def add_chunks(self, documents, vectors):
        for doc, vector in zip(documents, vectors):
            self.put("material_embeddings", {
                "id": str(uuid.uuid4()),
                "material_id": doc.metadata["material_id"],
                "content": doc.page_content,
                "embedding": vector,
                "metadata": doc.metadata,
            })

    def search_chunks(self, user_subject_id, question, query_vector=None, limit=5):
        words = set(re.findall(r"\w{3,}", question.lower()))

        def score(chunk):
            vector = chunk.get("embedding")
            if query_vector and vector:
                norm = math.sqrt(sum(a * a for a in vector)) * math.sqrt(sum(b * b for b in query_vector))
                return sum(a * b for a, b in zip(vector, query_vector)) / norm if norm else 0
            return len(words & set(re.findall(r"\w{3,}", chunk["content"].lower())))

        mine = [c for c in self.rows("material_embeddings") if c["metadata"].get("user_subject_id") == user_subject_id]
        ranked = sorted(mine, key=score, reverse=True)[:limit]
        return [{"chunk_text": c["content"]} for c in ranked if score(c) > 0]


class Query:
    def __init__(self, db, table):
        self.db, self.name = db, table
        self.action, self.payload, self.columns = "select", None, "*"
        self.filters, self.orders, self.max_rows = [], [], None

    def select(self, columns="*"):
        self.columns = columns
        return self

    def insert(self, payload):
        self.action, self.payload = "insert", payload
        return self

    def update(self, payload):
        self.action, self.payload = "update", payload
        return self

    def delete(self):
        self.action = "delete"
        return self

    def eq(self, column, value):
        self.filters.append((column, value, True))
        return self

    def neq(self, column, value):
        self.filters.append((column, value, False))
        return self

    def order(self, column, desc=False, nullsfirst=False):
        self.orders.append((column, desc, nullsfirst))
        return self

    def limit(self, count):
        self.max_rows = count
        return self

    def _matches(self, row):
        for column, value, wanted in self.filters:
            if "->>" in column:
                outer, inner = column.split("->>")
                actual = (row.get(outer) or {}).get(inner)
            else:
                actual = row.get(column)
            if (str(actual) == str(value)) != wanted:
                return False
        return True

    def execute(self):
        with self.db.lock:
            if self.action == "insert":
                return SimpleNamespace(data=[self._insert(item) for item in self._items()])

            found = [r for r in self.db.rows(self.name) if self._matches(r)]
            if self.action == "update":
                found = [{**r, **self.payload, "updated_at": datetime.now().isoformat()} for r in found]
                for row in found:
                    self.db.put(self.name, row)
            elif self.action == "delete":
                for row in found:
                    self.db.remove(self.name, row)
            else:
                found = self._shape(found)
            return SimpleNamespace(data=found)

    def _items(self):
        return self.payload if isinstance(self.payload, list) else [self.payload]

    def _insert(self, item):
        key = PRIMARY_KEYS[self.name]
        now = datetime.now().isoformat()
        row = {"created_at": now, **item}
        row.setdefault(key, str(uuid.uuid4()))
        if self.name == "materials":
            row.setdefault("upload_date", now)
        if self.name == "tasks":
            row.setdefault("updated_at", now)
            row.setdefault("status", "pending")
            row.setdefault("calculated_priority", 50.0)
        existing = self.db.rows(self.name)
        pair = ("task_id", "depends_on_task_id")
        if any(r[key] == row[key] for r in existing) or (
            self.name == "task_dependencies" and any(all(r[c] == row[c] for c in pair) for r in existing)
        ):
            raise ValueError("duplicate key value violates unique constraint")
        self.db.put(self.name, row)
        return row

    def _shape(self, found):
        for column, desc, nullsfirst in reversed(self.orders):
            present = sorted((r for r in found if r.get(column) is not None), key=lambda r: r[column], reverse=desc)
            missing = [r for r in found if r.get(column) is None]
            found = missing + present if nullsfirst else present + missing
        found = found[: self.max_rows]

        columns = [c.strip() for c in self.columns.split(",")]
        if "subjects(*)" in columns:
            subjects = {s["subject_id"]: s for s in self.db.rows("subjects")}
            return [{**r, "subjects": subjects.get(r.get("subject_id"))} for r in found]
        if "!" in self.columns:
            raise ValueError("Joins are not supported locally")
        if "*" in columns:
            return found
        return [{c: r.get(c) for c in columns} for r in found]


class LocalStorage:
    def __init__(self, root, base_url):
        self.root, self.base_url = root.resolve(), base_url

    def from_(self, bucket):
        return self

    def path_for(self, name):
        target = (self.root / name).resolve()
        if self.root not in target.parents:
            raise ValueError("Invalid file path")
        return target

    def upload(self, path, file, file_options=None):
        target = self.path_for(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(file)

    def get_public_url(self, path):
        return "%s/files/%s" % (self.base_url, path)

    def remove(self, paths):
        for path in paths:
            target = self.path_for(path)
            if target.exists():
                target.unlink()
