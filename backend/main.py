import os
import sqlite3
from collections import Counter, defaultdict, deque
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from time import monotonic
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from perception.audio import audio_extension
from perception.image import validate_image
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

from .demo import ROOT, DataLoader, Router, display, make_input, snapshot

load_dotenv(ROOT / ".env")
app = FastAPI(title="NotifyMe", version="1.0")
data = DataLoader()
LIVE = os.getenv("NOTIFYME_LIVE") == "1" and bool(os.getenv("GROQ_API_KEY"))
DB = Path(os.getenv("NOTIFYME_DB", ROOT / ".runtime" / "history.sqlite3"))
requests = defaultdict(deque)
api = "/api/v1"
MAX_UPLOAD = 4 * 1024 * 1024


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.method == "POST":
        now = monotonic()
        for address in list(requests):
            if not requests[address] or now - requests[address][-1] > 60:
                del requests[address]
        window = requests[request.client.host if request.client else "local"]
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= 20:
            return JSONResponse({"detail": "Please wait one minute."}, 429)
        window.append(now)
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or int(length) > MAX_UPLOAD + 16384:
            return JSONResponse({"detail": "Provide a request up to 4 MB."}, 413)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Check the recipient, contact and message length."}, 422)


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    user: str = "u_001"
    contact: str = "u_041"
    text: str = Field(min_length=1, max_length=3000)


class Batch(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=10)


def prepare(user, contact, text):
    if user not in data.users or contact not in (
        data.users.keys() | data.groups.keys() | data.businesses.keys()
    ):
        raise HTTPException(422, "Unknown recipient or contact")
    return make_input(uuid4().hex, text, user, contact)


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS decisions (
        created TEXT DEFAULT CURRENT_TIMESTAMP, action TEXT, category TEXT, source TEXT, latency_ms REAL)""")
    return db


def process(rows):
    results = Router(data, "hybrid" if LIVE else "offline").run(rows)
    with closing(connect()) as db, db:
        db.executemany(
            "INSERT INTO decisions(action,category,source,latency_ms) VALUES(?,?,?,?)",
            [(r["action"], r["message_type"], r["source"], r["latency_ms"]) for r in results],
        )
        db.execute("DELETE FROM decisions WHERE rowid <= (SELECT MAX(rowid) FROM decisions) - 1000")
    return [display(data, m, r) for m, r in zip(rows, results)]


@app.get("/health")
def health():
    return {"status": "ok", "live": LIVE}


@app.get("/demo.json", include_in_schema=False)
@app.get(api + "/demo")
@lru_cache(maxsize=1)
def demo():
    return snapshot(data)


@app.get(api + "/users")
def users():
    return {
        "users": sorted(data.users),
        "groups": sorted(data.groups),
        "businesses": sorted(data.businesses),
    }


@app.post(api + "/route")
def route(message: Message):
    return process([prepare(**message.model_dump())])[0]


@app.post(api + "/route/batch")
def batch(batch: Batch):
    return process([prepare(**item.model_dump()) for item in batch.messages])


@app.post(api + "/route/media")
async def media(
    file: UploadFile = File(),
    user: str = Form("u_001"),
    contact: str = Form("u_041"),
    text: str = Form("", max_length=3000),
):
    if not LIVE:
        raise HTTPException(409, "Enable live mode to extract media.")
    row = prepare(user, contact, text)
    payload = await file.read(MAX_UPLOAD + 1)
    if len(payload) > MAX_UPLOAD:
        raise HTTPException(413, "File exceeds 4 MB")
    try:
        if file.content_type in ("image/jpeg", "image/png"):
            if validate_image(payload) != file.content_type:
                raise ValueError
            row["media_type"] = "image"
        else:
            ext = audio_extension(payload)
            if (
                file.content_type
                not in {"wav": ("audio/wav", "audio/x-wav"), "mp3": ("audio/mpeg", "audio/mp3")}[
                    ext
                ]
            ):
                raise ValueError
            row["media_type"] = "voice"
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(415, "Use a valid JPEG, PNG, MP3 or WAV file.") from None
    row["upload"] = payload
    return (await run_in_threadpool(process, [row]))[0]


@app.get(api + "/history")
def history():
    with closing(connect()) as db:
        return [
            dict(r) for r in db.execute("SELECT * FROM decisions ORDER BY rowid DESC LIMIT 100")
        ]


@app.get(api + "/analytics")
def analytics():
    with closing(connect()) as db:
        rows = list(db.execute("SELECT * FROM decisions"))
    return {
        "routed": len(rows),
        "actions": Counter(r["action"] for r in rows),
        "categories": Counter(r["category"] for r in rows),
        "mean_ms": sum(r["latency_ms"] for r in rows) / max(len(rows), 1),
    }


dist = ROOT / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
