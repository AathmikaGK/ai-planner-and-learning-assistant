"""Embed many texts without going over Google's requests-per-minute limit.

Each text counts as one request, so a long document has to be spread over
several minutes on the free tier (100 requests a minute).
"""
import asyncio
import os
import random
import re
import threading
import time
from collections import deque

# Below the free limit of 100, which leaves room for chat questions meanwhile.
REQUESTS_PER_MINUTE = int(os.getenv("EMBEDDING_REQUESTS_PER_MINUTE") or 90)
BATCH_SIZE = 30
MAX_ATTEMPTS = 6
FIRST_BACKOFF = 5
MAX_BACKOFF = 60


class IndexingError(Exception):
    """A failure whose message can be shown to the user as it is."""


class RateLimiter:
    """At most `limit` requests in any `period` seconds, shared by all uploads."""

    def __init__(self, limit, period=60.0):
        if limit < 1:
            raise ValueError("The embedding limit must be at least 1 request a minute")
        self.limit, self.period = limit, period
        self.sent = deque()  # (time, number of requests)
        self.lock = threading.Lock()

    def _try_take(self, count):
        """Take the requests and return 0, or return the seconds to wait first."""
        with self.lock:
            now = time.monotonic()
            while self.sent and self.sent[0][0] <= now - self.period:
                self.sent.popleft()
            free = self.limit - sum(n for _, n in self.sent)
            if count <= free:
                self.sent.append((now, count))
                return 0
            for sent_at, n in self.sent:
                free += n
                if count <= free:
                    return max(sent_at + self.period - now, 0.01)
            raise ValueError("The batch is larger than the limit")

    async def take(self, count):
        while wait := self._try_take(count):
            await asyncio.sleep(wait)


rate_limiter = RateLimiter(REQUESTS_PER_MINUTE)


def _google_error(error):
    """LangChain wraps Google's error, so look for the one with a status code."""
    while error is not None:
        if isinstance(getattr(error, "code", None), int):
            return error
        error = error.__cause__
    return None


def _is_temporary(error):
    google = _google_error(error)
    if google:
        return google.code in (408, 429) or google.code >= 500
    while error is not None:
        # Covers dropped connections and timeouts from httpx and the standard library.
        if isinstance(error, OSError) or type(error).__module__.split(".")[0] in ("httpx", "httpcore"):
            return True
        error = error.__cause__
    return False


def _backoff(error, attempt):
    delay = min(FIRST_BACKOFF * 2 ** (attempt - 1), MAX_BACKOFF)
    asked = re.search(r"retryDelay\W+(\d+(?:\.\d+)?)s", str(error))
    if asked:
        delay = max(delay, float(asked.group(1)))
    return delay + random.uniform(0, 1)


def _explain(error):
    google = _google_error(error)
    code = google.code if google else None
    if code == 429:
        return "Google's embedding limit was still reached after several retries. Wait a few minutes and upload the file again."
    if code in (401, 403) or "API key not valid" in str(error):
        return "Google rejected the API key. Check GOOGLE_API_KEY."
    if code:
        return f"Google's embedding service returned an error ({code}). Try uploading the file again later."
    return "Could not reach Google's embedding service. Check the connection and upload the file again."


async def _embed_batch(embed, batch, limiter):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        await limiter.take(len(batch))
        try:
            # The client blocks, so it runs in a thread to keep the server responsive.
            return await asyncio.to_thread(embed, batch)
        except Exception as error:
            if "PerDay" in str(error):
                raise IndexingError(
                    "Google's daily embedding limit is used up. It resets at midnight US Pacific time. Upload the file again after that, or use a paid API key."
                ) from error
            if not _is_temporary(error) or attempt == MAX_ATTEMPTS:
                raise IndexingError(_explain(error)) from error
            delay = _backoff(error, attempt)
            print(f"Embedding attempt {attempt} failed, retrying in {delay:.0f}s")
            await asyncio.sleep(delay)


async def embed_in_batches(embed, texts, on_progress=None, limiter=None):
    """Return one vector per text. `on_progress(done, total)` is awaited after each batch."""
    limiter = limiter or rate_limiter
    size = min(BATCH_SIZE, limiter.limit)
    vectors = []
    for start in range(0, len(texts), size):
        batch = texts[start:start + size]
        found = await _embed_batch(embed, batch, limiter)
        if len(found) != len(batch):
            raise IndexingError("Google returned an incomplete result. Try uploading the file again.")
        vectors.extend(found)
        if on_progress:
            await on_progress(len(vectors), len(texts))
    return vectors
