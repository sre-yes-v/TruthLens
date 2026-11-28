# TruthLens Backend: Build-Along Study Guide

Learn by typing. Every lesson says what to do, why you do it, and how to check that it works.

## How to use this guide

- **Type the code yourself. Do not paste it.** Typing makes you read every line, and that is how you learn it.
- **After each lesson, run its check.** If the check fails, fix it before moving on. Later lessons build on earlier ones.
- **Commit to Git after each lesson**, for example `git add .` then `git commit -m "lesson 4: upload endpoint"`. You get a history of your work and a way back if you break something.
- **Every lesson ends with a viva question.** If you cannot answer it in your own words, read the lesson again.
- **Tools you need:** Python 3.10 or newer (from python.org; tick *Add Python to PATH* during install), VS Code, and Git. Check with `python --version` in a terminal.

## The big picture: how one request travels

Keep this picture in your head. Every lesson builds one box of it.

```
Frontend (Next.js)  --- POST /upload --->  API layer (routes.py)
                                             checks the file, makes a session
                                                  |
                                                  v
                                           Orchestrator (lesson 12)
                                                  | runs the engines
          +----------+-----------+-----------+----------+
          Metadata    OCR        Privacy    Forensics    AI
          engine      engine     engine     engine       module
          +----------+-----------+-----------+----------+
                                                  |
                                                  v
                                      Scoring (the formulas)
                                                  |
                                                  v
                              Report JSON  --->  back to the frontend
```

The code is split into four kinds of file, and the split is the most important design idea in the project:

- **API layer** (`api/routes.py`): thin. It receives requests, checks them and hands work to others. No analysis logic lives here.
- **Engines** (`engines/`): each one looks at the image and answers one question. Each is a separate file that works alone, so one can fail without taking the others down (your SRS requires this, NFR-2.1 and NFR-6.1).
- **Scoring** (`scoring/`): pure formulas. Numbers in, number out. This makes them easy to test against the worked examples in your SRS.
- **Config** (`config.py`): every weight and threshold in one place, so tuning later means editing one file.

## Roadmap

| Lesson | What you build | Why it matters | Status |
| --- | --- | --- | --- |
| 1 | Folder structure and virtual environment | A clean base that anyone can recreate | Written |
| 2 | First API endpoint and CORS | Proves the server runs and the frontend can reach it | Written |
| 3 | Config file | One place for all weights and thresholds | Written |
| 4 | Upload endpoint, errors and sessions | The front door of the system | Written |
| 5 | Automated tests | Catch mistakes the moment they happen | Written |
| 6 | Metadata engine | Your first real engine | Written |
| 7 | Scoring formulas | The numbers shown on your screen | Written |
| 8 | OCR engine | Text and personal information | Next |
| 9 | Forensics (ELA) engine | Manipulation signs | Next |
| 10 | Privacy detection | Faces, plates, QR codes, ID cards | Next |
| 11 | AI classifier | AI-generated likelihood | Next |
| 12 | Orchestrator and live progress (SSE) | Runs everything and streams progress | Next |
| 13 | Report and download | The final output | Next |
| 14 | Sanitize | Blur and strip metadata | Next |
| 15 | Database and cleanup | Storage and 24-hour deletion | Next |
| 16 | Test set, tuning and accuracy | Real numbers for your viva | Next |

---

## Lesson 1: Folder structure and virtual environment

**Goal:** create the project skeleton and an isolated Python environment.

### Why a virtual environment?

Python libraries are installed on your whole computer by default. Two projects that need different versions of the same library then fight each other. A **virtual environment** (venv) is a private copy of Python for one project: the libraries you install go inside the project folder only. Your `requirements.txt` file lists them, so your guide or an examiner can recreate the exact setup with one command.

### Step 1: create the backend folder

Open a terminal in your repository folder (the one that contains `docs` and `frontend`) and run:

```
mkdir backend
cd backend
python -m venv venv
```

The last command creates a folder called `venv`. If `python` is not recognised on Windows, try `py` instead.

### Step 2: activate it

PowerShell:

```
venv\Scripts\Activate.ps1
```

If PowerShell refuses to run the script, run this once, then close and reopen the terminal and activate again:

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Command Prompt (cmd) instead uses `venv\Scripts\activate`. When it works, your prompt starts with `(venv)`. **You must activate it every time you open a new terminal for this project.**

### Step 3: create the folders and files

In VS Code, open the `backend` folder and create this structure with right-click, New Folder and New File:

```
backend/
  app/
    __init__.py
    main.py
    config.py
    errors.py
    store.py
    api/
      __init__.py
      routes.py
    engines/
      __init__.py
      metadata.py
    scoring/
      __init__.py
      scoring.py
  tests/
    __init__.py
    conftest.py
  data/
    uploads/
  requirements.txt
  .gitignore
```

The `__init__.py` files stay **empty**. Their job is to tell Python that a folder is a package, so that lines like `from app.config import WEIGHTS` work. Forgetting one is the most common cause of "No module named app" errors.

### Step 4: requirements.txt

Type this into `requirements.txt`:

```
fastapi>=0.110
uvicorn[standard]>=0.29
python-multipart>=0.0.9
pillow>=10.0
pytest>=8.0
httpx>=0.27
```

| Package | Why you need it |
| --- | --- |
| fastapi | The web framework: lets you write endpoints as ordinary Python functions |
| uvicorn | The server program that actually runs your FastAPI app |
| python-multipart | Lets FastAPI receive file uploads (multipart form data) |
| pillow | Opens images, checks they are real, reads EXIF, and later does ELA |
| pytest | Runs your automated tests |
| httpx | Needed by FastAPI's test client in lesson 5 |

Install them:

```
pip install -r requirements.txt
```

### Step 5: .gitignore

Type this into `.gitignore`:

```
venv/
__pycache__/
.pytest_cache/
data/uploads/*
!data/uploads/.gitkeep
.env
```

**Why:** `venv` is huge and can be recreated, so it should not be in Git. `data/uploads` holds users' images, and committing them would break your own privacy promise (SRS Section 12.2).

### Check

```
python -c "import fastapi, PIL; print('ok')"
```

You should see `ok`.

**Viva question:** Why do we use a virtual environment and a requirements file?

---

## Lesson 2: First API endpoint and CORS

**Goal:** a server that runs, answers a request, and accepts calls from your frontend.

### Type this into app/main.py

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="TruthLens API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}
```

### What each part does

- `app = FastAPI(...)` creates the application object. Everything else attaches to it.
- `@app.get("/health")` is a **decorator**. It registers the function below it as the handler for `GET /health`. When a request arrives, FastAPI runs the function.
- The function returns a Python dictionary. FastAPI turns it into JSON automatically.
- `add_middleware(CORSMiddleware, ...)` explains below.

### Why CORS?

Your frontend runs at `localhost:3000` and your backend at `localhost:8000`. A browser treats different ports as different **origins**, and by default it blocks a page from reading responses from another origin. The server must say "this origin is allowed". That is what the middleware does. Without it you get a red **CORS error** in the browser even though the backend works perfectly. It is the single most common beginner problem when connecting a frontend to a backend.

### Run it

From the `backend` folder, with `(venv)` active:

```
uvicorn app.main:app --reload --port 8000
```

- `app.main:app` means: in the file `app/main.py`, use the variable named `app`.
- `--reload` restarts the server every time you save a file. Use it only while developing.

### Check

1. Open `http://localhost:8000/health` in the browser. You see `{"status":"ok"}`.
2. Open `http://localhost:8000/docs`. FastAPI built an interactive documentation page from your code. You can click an endpoint, press **Try it out**, and call it. You will use this page all through the project, and it is excellent in a demo.

### If it fails

- *uvicorn is not recognised*: the venv is not active, or you did not run `pip install`.
- *Could not import module app.main*: you are not in the `backend` folder, or `app/__init__.py` is missing.

### Exercise

Add a second endpoint, `GET /version`, that returns `{"version": "0.1.0"}`. Save, and refresh `/docs` without restarting: it appears.

**Viva question:** What is CORS and why did we add it?

---

## Lesson 3: The config file

**Goal:** one file that holds every number and rule the system uses.

### Why a config file?

Your scoring formulas contain numbers such as the weights 0.35 and 0.30. Those are starting estimates, and in lesson 16 you will **tune** them. If those numbers are buried inside the logic, tuning means hunting through many files and mistakes follow. Put them in one file and the rest of the code just reads them. This is also an SRS requirement (NFR-6.3). The rule is simple: **no magic numbers in the logic.**

### Type this into app/config.py

```python
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"

# ---- Upload rules (SRS FR-1.x) ----
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_FORMATS = {
    "JPEG": {"ext": ".jpg", "mime": "image/jpeg"},
    "PNG": {"ext": ".png", "mime": "image/png"},
    "WEBP": {"ext": ".webp", "mime": "image/webp"},
}
FRONTEND_ORIGINS = ["http://localhost:3000"]

# ---- Authenticity weights (SRS Section 6.7). Must add up to 1.0 ----
WEIGHTS = {"forensics": 0.35, "ai": 0.30, "metadata": 0.20, "ocr": 0.15}

# ---- AI probability clue weights (SRS Section 6.6) ----
AI_CLUE_WEIGHTS = {"classifier": 0.50, "metadata": 0.20, "ela": 0.20, "ocr": 0.10}

# ---- Forensic score (SRS Section 6.4) ----
ELA_QUALITY = 90
ELA_BLOCK_SIZE = 16
ELA_SIGMA_MULTIPLIER = 2
ELA_UNUSUAL_BLOCK_FRACTION_FOR_MAX = 0.10
FORENSIC_WEIGHTS = {"ela": 0.5, "double_compression": 0.3, "contradiction": 0.2}

# ---- OCR consistency (SRS Section 6.5) ----
OCR_MIN_WORDS = 5

# ---- Privacy risk severities (SRS Section 6.8) ----
PRIVACY_SEVERITY = {
    "id_document": 0.90,
    "gps": 0.70,
    "address": 0.60,
    "face": 0.60,
    "plate": 0.50,
    "phone": 0.40,
    "email": 0.40,
    "name": 0.30,
    "certificate": 0.30,
    "qr": 0.30,
}

# ---- Metadata risk points (SRS Section 6.3) ----
METADATA_POINTS = {
    "ai_generator": 60,
    "editing_software": 40,
    "time_mismatch": 20,
    "no_metadata": 15,
    "no_camera": 10,
}
TIME_MISMATCH_SECONDS = 24 * 60 * 60

# ---- Shared-image detection (SRS Section 7.2) ----
SHARED_IMAGE_SIZES = {1080, 1280, 1600, 2048}
SHARED_FILENAME_PATTERNS = [
    r"^(IMG|VID)-\d{8}-WA\d+",   # WhatsApp
    r"^WhatsApp Image",
    r"^FB_IMG_",                  # Facebook
    r"^received_\d+",             # Messenger
    r"^telegram",                 # Telegram
]

EDITING_KEYWORDS = [
    "photoshop", "lightroom", "gimp", "snapseed", "pixelmator",
    "affinity photo", "canva", "picsart", "paint.net", "capture one",
]
AI_GENERATOR_KEYWORDS = [
    "stable diffusion", "midjourney", "dall-e", "dalle", "comfyui",
    "automatic1111", "firefly", "novelai", "leonardo.ai", "stability.ai", "sdxl",
]
# PNG text chunks that AI tools commonly write
AI_PNG_KEYS = {"parameters", "prompt", "workflow"}

# safety net: catches a typo in the weights the moment the app starts
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, "WEIGHTS must add up to 1.0"
assert abs(sum(AI_CLUE_WEIGHTS.values()) - 1.0) < 1e-9, "AI_CLUE_WEIGHTS must add up to 1.0"
```

### Things worth understanding

- `Path(__file__).resolve().parent.parent`: `__file__` is the path of `config.py`. Two `.parent` steps go up from `app/` to `backend/`. This gives the right folder no matter where you start the server from.
- `15 * 1024 * 1024` is written out instead of `15728640` so a reader sees it means 15 megabytes.
- Dictionaries such as `WEIGHTS` let the scoring code say `WEIGHTS["forensics"]` instead of remembering a number.
- Each section comment names the SRS section it comes from. If an examiner asks "where does 0.35 come from?", you point to Section 6.7.
- The two `assert` lines at the bottom make the program stop with a clear message if you ever edit the weights so they no longer add up to 1.

### Check

```
python -c "from app import config; print(config.WEIGHTS)"
```

You should see the four weights printed.

### Exercise

Temporarily change `"forensics": 0.35` to `0.40` and run the check again. The assertion error shows the safety net works. Change it back.

**Viva question:** Why are the weights in a config file and not written inside the formulas?

---

## Lesson 4: Upload endpoint, errors and sessions

**Goal:** accept an image, check that it is really an image, save it safely and give back a session ID. This is the front door of the system, so it must be strict.

### Concepts first

- **Multipart upload.** When a browser sends a file it uses a format called multipart form data. In FastAPI the file arrives as an `UploadFile` object. This is why `python-multipart` is installed.
- **Never trust the file name or the declared type.** Anyone can rename `virus.exe` to `photo.jpg`. So we check the **content**: Pillow tries to open the bytes as an image, and `verify()` checks the file is not corrupted. Real image files start with fixed signature bytes (called magic bytes), and Pillow reads those. This matches SRS FR-1.3.
- **Random file names on disk.** If we saved the file under the name the user gave, a name like `../../something` could write outside our folder (a *path traversal* attack), and names could be guessed. We save as a random name and keep the original name only in the session record (SRS NFR-3.3). We still need the original name later, because names like `IMG-20260104-WA0012.jpg` are a clue for the shared-image rule.
- **Size limit with one extra byte.** We read `MAX + 1` bytes. If we got more than `MAX`, the file is too big. This stops a huge upload from filling memory.
- **Status codes tell the client what happened:** 201 created, 404 not found, 413 too large, 422 file cannot be processed.
- **One error shape.** Every error returns `{error_code, message, session_id}`, so your frontend needs only one way to show errors (SRS Section 10.4).
- **Sessions.** Each upload gets a session ID that ties together everything we learn about that image. For now sessions live in a plain Python dictionary. In lesson 15 they move to a database. Because we hide the dictionary behind three small functions, only `store.py` changes then.

### File 1: app/errors.py

```python
from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, status_code: int, error_code: str, message: str,
                 session_id: str | None = None):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.session_id = session_id


async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error_code": exc.error_code, "message": exc.message,
                 "session_id": exc.session_id},
    )
```

**How it works:** anywhere in the code you can write `raise ApiError(422, "invalid_image", "...")`. FastAPI catches it using the handler we register in `main.py` and turns it into the JSON response. The route code stays clean because it never builds error responses by hand.

### File 2: app/store.py

```python
from datetime import datetime, timezone
from typing import Optional

_sessions: dict = {}


def create_session(session_id: str, **fields) -> dict:
    session = {"session_id": session_id,
               "created_at": datetime.now(timezone.utc).isoformat(),
               "status": "uploaded", **fields}
    _sessions[session_id] = session
    return session


def get_session(session_id: str) -> Optional[dict]:
    return _sessions.get(session_id)


def delete_session(session_id: str) -> Optional[dict]:
    return _sessions.pop(session_id, None)
```

**Notes:** the leading underscore in `_sessions` is a Python convention meaning "private, do not touch from outside". `**fields` lets the caller pass any extra data (file path, original name) as named arguments. The limitation: everything is lost when the server restarts. That is fine while learning.

### File 3: app/api/routes.py

```python
import io
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, File, UploadFile
from PIL import Image

from app import config, store
from app.errors import ApiError

router = APIRouter(prefix="/api/v1")


def _validate_image(data: bytes, declared_mime: str | None) -> str:
    """FR-1.1, FR-1.3, FR-1.5: check the real content, not just the name."""
    try:
        with Image.open(io.BytesIO(data)) as img:
            fmt = img.format
            img.verify()
    except Exception:
        raise ApiError(422, "invalid_image", "The file is corrupted or is not a readable image.")
    if fmt not in config.ALLOWED_FORMATS:
        raise ApiError(422, "unsupported_format", "Only JPEG, PNG and WEBP images are accepted.")
    expected = config.ALLOWED_FORMATS[fmt]["mime"]
    if declared_mime and declared_mime != expected:
        raise ApiError(422, "content_mismatch",
                       "The file content does not match its declared type.")
    return fmt


@router.post("/upload", status_code=201)
async def upload(file: UploadFile = File(...)):
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ApiError(413, "file_too_large",
                       f"The file is larger than {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    if not data:
        raise ApiError(422, "empty_file", "The uploaded file is empty.")

    fmt = _validate_image(data, file.content_type)

    session_id = str(uuid.uuid4())
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = config.UPLOAD_DIR / f"{uuid.uuid4().hex}{config.ALLOWED_FORMATS[fmt]['ext']}"
    path.write_bytes(data)

    store.create_session(
        session_id,
        path=str(path),
        original_filename=os.path.basename(file.filename or ""),
        format=fmt,
        size_bytes=len(data),
    )
    return {"session_id": session_id}


def _session_or_404(session_id: str) -> dict:
    session = store.get_session(session_id)
    if session is None:
        raise ApiError(404, "session_not_found", "No such session.", session_id)
    return session


@router.get("/analyze/status/{session_id}")
def status(session_id: str):
    session = _session_or_404(session_id)
    return {"session_id": session_id, "status": session["status"]}


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(session_id: str):
    session = _session_or_404(session_id)
    Path(session["path"]).unlink(missing_ok=True)
    store.delete_session(session_id)
```

### Walking through the upload function

1. `file: UploadFile = File(...)` tells FastAPI to expect a file in the request.
2. `await file.read(MAX + 1)`: the `await` is there because the function is `async`, so the server can serve other requests while waiting for the upload to arrive.
3. Size check, then empty check, then content validation. The cheapest checks come first.
4. `uuid.uuid4()` makes a random ID such as `3f2b...`. It is used for the session ID and, separately, for the file name.
5. `os.path.basename(...)` removes any folder part from the original name, so `../../evil.jpg` becomes `evil.jpg`.
6. The route calls `config.MAX_UPLOAD_BYTES` through the `config` module instead of importing the number directly. Remember this: it is what lets the tests in lesson 5 change the limit temporarily.

### File 4: update app/main.py

Replace the contents with:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.api.routes import router
from app.errors import ApiError, api_error_handler

app = FastAPI(title="TruthLens API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(ApiError, api_error_handler)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}
```

Two new lines do the wiring: `add_exception_handler` connects `ApiError` to the handler, and `include_router` plugs in all the routes from `routes.py`. The CORS origins now come from the config file.

### Check

1. Start the server and open `http://localhost:8000/docs`.
2. Open **POST /api/v1/upload**, press **Try it out**, choose a JPEG and press **Execute**. You should see status `201` and a `session_id`.
3. Look in `backend/data/uploads`. The file is there under a random name.
4. Copy the `session_id` into **GET /api/v1/analyze/status/{session\_id}**. You should see `"status": "uploaded"`.
5. Rename a text file to `fake.jpg` and upload it. You should see `422` with `invalid_image`.

### If it fails

- *Form data requires "python-multipart"*: it is not installed. Run `pip install python-multipart`.
- *TypeError about the `|` symbol*: your Python is older than 3.10.
- *Status 422 on a good JPEG from a script*: the file was sent without its type. Use the `/docs` page, which sends it properly.

### Exercise

In `config.py` set `MAX_UPLOAD_BYTES = 1000`, restart, and upload any normal photo. You should get `413`. Change it back.

**Viva questions:** Why do we check the file content instead of its extension? Why is the file saved under a random name?

---

## Lesson 5: Automated tests

**Goal:** write tests that check the upload endpoint by themselves, so you never have to click through `/docs` again to see if something broke.

### Why tests?

A test is a small program that calls your code and checks the result. When you change something in lesson 12, you run all tests in two seconds and learn immediately if lesson 4 still works. Tests are also strong evidence in a project report: your SRS promises at least 60% coverage on the engine layer (NFR-6.2), and the testing chapter needs real results.

### How pytest works

- Any file named `test_*.py` and any function named `test_*` is run automatically.
- Inside a test you use `assert`. If the condition is false the test fails and pytest shows exactly which line.
- A **fixture** is shared setup code. The `conftest.py` file holds fixtures that all tests can use.
- `TestClient` from FastAPI pretends to be a browser. It calls your app directly without starting a server.

### File: tests/conftest.py

```python
import io

import pytest
from PIL import Image

from app import config


@pytest.fixture(autouse=True)
def temp_upload_dir(tmp_path, monkeypatch):
    """Tests never write into the real data folder."""
    monkeypatch.setattr(config, "UPLOAD_DIR", tmp_path)


def image_bytes(size=(800, 600), fmt="JPEG"):
    buf = io.BytesIO()
    Image.new("RGB", size, (10, 20, 30)).save(buf, fmt)
    return buf.getvalue()
```

**What this does:** `autouse=True` runs the fixture before every test. `monkeypatch.setattr` temporarily replaces `config.UPLOAD_DIR` with a throw-away folder that pytest deletes afterwards, so tests never fill your real uploads folder. `image_bytes` builds a small valid image in memory, so you need no sample files.

### File: tests/test\_api.py

```python
import os

from fastapi.testclient import TestClient

from app import config, store
from app.main import app
from tests.conftest import image_bytes

client = TestClient(app)


def upload(data, name="photo.jpg", mime="image/jpeg"):
    return client.post("/api/v1/upload", files={"file": (name, data, mime)})


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_upload_valid_jpeg():
    r = upload(image_bytes())
    assert r.status_code == 201
    sid = r.json()["session_id"]
    assert store.get_session(sid)["format"] == "JPEG"
    assert client.get(f"/api/v1/analyze/status/{sid}").json()["status"] == "uploaded"


def test_uploaded_file_gets_a_random_name():
    sid = upload(image_bytes(), name="../../evil name.jpg").json()["session_id"]
    saved = store.get_session(sid)["path"]
    assert "evil" not in saved
    assert store.get_session(sid)["original_filename"] == "evil name.jpg"


def test_upload_png_and_webp():
    assert upload(image_bytes(fmt="PNG"), "a.png", "image/png").status_code == 201
    assert upload(image_bytes(fmt="WEBP"), "a.webp", "image/webp").status_code == 201


def test_rejects_corrupted_file():
    r = upload(b"this is not an image")
    assert r.status_code == 422
    assert r.json()["error_code"] == "invalid_image"
    assert set(r.json()) == {"error_code", "message", "session_id"}


def test_rejects_unsupported_format():
    r = upload(image_bytes(fmt="GIF"), "a.gif", "image/gif")
    assert r.status_code == 422
    assert r.json()["error_code"] == "unsupported_format"


def test_rejects_disguised_file():
    # a PNG sent with a JPEG name and type
    r = upload(image_bytes(fmt="PNG"), "a.jpg", "image/jpeg")
    assert r.status_code == 422
    assert r.json()["error_code"] == "content_mismatch"


def test_rejects_too_large(monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 1000)
    r = upload(image_bytes(size=(600, 600)))
    assert r.status_code == 413


def test_unknown_session_is_404():
    r = client.get("/api/v1/analyze/status/does-not-exist")
    assert r.status_code == 404
    assert r.json()["error_code"] == "session_not_found"


def test_delete_session_removes_file():
    sid = upload(image_bytes()).json()["session_id"]
    path = store.get_session(sid)["path"]
    assert client.delete(f"/api/v1/sessions/{sid}").status_code == 204
    assert store.get_session(sid) is None
    assert not os.path.exists(path)
```

### Run them

```
python -m pytest -q
```

You should see a row of dots and a line like `10 passed`. Each dot is one passing test.

### Reading the tests

Each test follows the same three steps: **arrange** (build an input), **act** (call the endpoint), **assert** (check the result). `test_rejects_disguised_file` is the one to explain in your viva: it uploads a real PNG but claims it is a JPEG, and the server must notice that the content and the claim disagree.

### Exercise

Break something on purpose. In `routes.py` change `422` to `400` in the `invalid_image` error, run the tests, and read the failure message. Then fix it. Learning to read a failing test is half of the skill.

**Viva question:** What does an automated test give you that clicking through `/docs` does not?

---

## Lesson 6: The metadata engine

**Goal:** your first real engine. It reads the hidden information inside a photo and turns it into findings and a score.

### Concepts first

- **EXIF** is information a camera writes inside the image file: camera make and model, time taken, settings, and often the **GPS position**. It matters twice in TruthLens: for forensics (editing software leaves a name behind) and for privacy (GPS reveals where you were).
- **Tags are numbers.** Each piece of information has a numeric tag, usually written in hex. The ones we use: `0x010F` Make, `0x0110` Model, `0x0131` Software, `0x0132` modification time, `0x9003` original capture time.
- **Blocks (IFDs).** Tags live in blocks. Pillow gives the main block with `img.getexif()`. The *Exif* block (`0x8769`) and the *GPS* block (`0x8825`) are fetched with `exif.get_ifd(...)`.
- **GPS is stored as degrees, minutes and seconds** plus a letter (N, S, E or W). Convert with `decimal = degrees + minutes/60 + seconds/3600`, and make it negative for S or W. Example: 9 degrees 55 minutes 52 seconds North is `9 + 55/60 + 52/3600 = 9.9311`.
- **The engine returns a plain dictionary.** It takes a file path and the original file name and contains no web code. That makes it easy to test and easy to call from the orchestrator later.

The engine produces four things (SRS Sections 6.3, 6.6 and 7.2):

1. **Fields and findings** for the Metadata card on your screen.
2. **Metadata Risk Score M:** points for warning signs, capped at 100. GPS is *not* counted, because GPS does not make a photo fake. It is a privacy finding and is scored later in the Privacy Risk Score.
3. **AI clue `s_meta`:** a number from 0 to 1 that feeds the AI probability formula.
4. **Shared-Image Flag:** whether the image looks like it passed through WhatsApp, Instagram or similar, so that missing metadata is not blamed on the user.

### Part A: imports and helper functions (app/engines/metadata.py)

```python
import io
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from PIL import Image, ImageCms

from app import config

EXIF_IFD = 0x8769
GPS_IFD = 0x8825


def _parse_exif_time(value) -> Optional[datetime]:
    try:
        return datetime.strptime(str(value).strip(), "%Y:%m:%d %H:%M:%S")
    except (ValueError, TypeError):
        return None


def _dms_to_degrees(dms, ref) -> Optional[float]:
    try:
        d, m, s = (float(x) for x in dms)
    except (ValueError, TypeError):
        return None
    deg = d + m / 60 + s / 3600
    return -deg if str(ref).upper() in ("S", "W") else deg


def _read_gps(exif) -> Optional[dict]:
    gps = exif.get_ifd(GPS_IFD)
    if not gps or 2 not in gps or 4 not in gps:
        return None
    lat = _dms_to_degrees(gps[2], gps.get(1, "N"))
    lon = _dms_to_degrees(gps[4], gps.get(3, "E"))
    if lat is None or lon is None:
        return None
    return {"latitude": round(lat, 4), "longitude": round(lon, 4)}


def _color_profile(img: Image.Image, exif_ifd: dict) -> Optional[str]:
    icc = img.info.get("icc_profile")
    if icc:
        try:
            prof = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            return ImageCms.getProfileDescription(prof).strip() or "Embedded profile"
        except Exception:
            return "Embedded profile"
    if exif_ifd.get(0xA001) == 1:
        return "sRGB"
    return None


def _all_text_values(img: Image.Image, exif) -> list:
    """Every text value in the file's metadata, lower-cased, for keyword search."""
    values = []
    for v in img.info.values():
        if isinstance(v, (str, bytes)):
            values.append(v.decode("latin-1", "ignore") if isinstance(v, bytes) else v)
    for v in exif.values():
        if isinstance(v, str):
            values.append(v)
    return [v.lower() for v in values]


def _contains_any(texts: list, keywords: list) -> Optional[str]:
    for kw in keywords:
        if any(kw in t for t in texts):
            return kw
    return None
```

**Why it is written this way:**

- Real files are messy. A camera may write a broken date or no GPS letter. So the helpers use `try/except` and return `None` instead of crashing. A forensic tool must survive bad input.
- `Optional[datetime]` is a hint that the function returns either a date or `None`.
- In `_read_gps`, GPS tags 1 to 4 are: 1 latitude letter, 2 latitude numbers, 3 longitude letter, 4 longitude numbers. If the numbers are missing we return `None`, which means "no GPS".
- `_all_text_values` gathers every text string in the file so we can search it for AI-tool names. PNG files from AI tools often hide their prompt in a text chunk (`img.info`). Everything is lower-cased so the search ignores capital letters.

### Part B: the Shared-Image Flag

Add below the helpers:

```python
def shared_image_signals(width: int, height: int, filename: str,
                         has_camera: bool, has_capture_time: bool) -> dict:
    s1 = (not has_camera) and (not has_capture_time)
    # either side: an Instagram portrait is 1080 x 1350, so the longest side alone would miss it
    s2 = width in config.SHARED_IMAGE_SIZES or height in config.SHARED_IMAGE_SIZES
    s3 = any(re.match(p, filename or "", re.IGNORECASE)
             for p in config.SHARED_FILENAME_PATTERNS)
    s4 = False  # TODO: compare JPEG quantization tables with app profiles (lesson 16)
    triggered = [name for name, on in (("S1", s1), ("S2", s2), ("S3", s3), ("S4", s4)) if on]
    flag = s1 and (s2 or s3 or s4)   # Rule: S1 AND (S2 OR S3 OR S4)
    return {"flag": flag, "signals": triggered}
```

**The idea:** a genuine camera original keeps its camera data, so the flag needs **S1** (no camera and no capture time) as a must-have. Then it needs at least one supporting hint: **S2** the size is one that apps produce, **S3** the file name looks like WhatsApp or similar, **S4** the compression matches a known app (not built yet). Requiring S1 prevents a real camera photo from being flagged just because its size happens to be 1600.

The function returns *which* signals fired, not only yes or no. The report stores them so the decision can be checked (SRS FR-12.5).

### Part C: the main function

```python
def analyze_metadata(path: Path, original_filename: str = "") -> dict:
    with Image.open(path) as img:
        width, height = img.size
        exif = img.getexif()
        exif_ifd = exif.get_ifd(EXIF_IFD)
        texts = _all_text_values(img, exif)
        png_keys = {str(k).lower() for k in img.info.keys()}
        profile = _color_profile(img, exif_ifd)

    make = exif.get(0x010F)
    model = exif.get(0x0110)
    software = exif.get(0x0131)
    captured_raw = exif_ifd.get(0x9003)
    modified_raw = exif.get(0x0132)
    has_exif = len(exif) > 0
    has_camera = bool(make or model)
    camera = " ".join(str(x).strip() for x in (make, model) if x) or None
    gps = _read_gps(exif)

    editor = _contains_any([str(software).lower()] if software else [], config.EDITING_KEYWORDS)
    ai_name = _contains_any(texts, config.AI_GENERATOR_KEYWORDS)
    ai_png_chunk = bool(png_keys & config.AI_PNG_KEYS)
    ai_generator = bool(ai_name or ai_png_chunk)

    t_cap, t_mod = _parse_exif_time(captured_raw), _parse_exif_time(modified_raw)
    time_mismatch = bool(t_cap and t_mod and
                         abs((t_mod - t_cap).total_seconds()) > config.TIME_MISMATCH_SECONDS)

    shared = shared_image_signals(width, height, original_filename, has_camera, bool(captured_raw))

    # ---- Metadata Risk Score M (Section 6.3): add points, cap at 100
    pts = config.METADATA_POINTS
    points = []
    if ai_generator:
        points.append(("AI generator signature found", pts["ai_generator"]))
    if editor:
        points.append(("Editing software found", pts["editing_software"]))
    if time_mismatch:
        points.append(("Capture and modification time disagree", pts["time_mismatch"]))
    if not has_exif and not shared["flag"]:
        points.append(("No metadata at all", pts["no_metadata"]))
    if has_exif and not has_camera:
        points.append(("Metadata present but camera make/model missing", pts["no_camera"]))
    m_score = min(100, sum(p for _, p in points))

    # ---- Metadata clue for the AI probability (Section 6.6)
    if ai_generator:
        s_meta = 1.0
    elif shared["flag"]:
        s_meta = 0.3
    elif not has_exif:
        s_meta = 0.6
    elif has_camera and captured_raw:
        s_meta = 0.0
    else:
        s_meta = 0.2

    # ---- Findings shown in the "What this means" list (FR-2.7)
    findings = []
    if gps:
        findings.append({"tag": "PRIVACY", "text": "GPS location embedded"})
    if ai_generator:
        findings.append({"tag": "WARN", "text": "AI generator signature found in metadata"})
    findings.append({"tag": "WARN", "text": f"Editing software found: {software}"} if editor
                    else {"tag": "OK", "text": "No editing software found"})
    if time_mismatch:
        findings.append({"tag": "WARN", "text": "Capture time and modification time disagree"})
    elif t_cap:
        findings.append({"tag": "OK", "text": "Capture time is consistent"})
    if not has_exif:
        text = ("Metadata probably removed by a sharing app" if shared["flag"]
                else "Metadata absent or stripped")
        findings.append({"tag": "INFO", "text": text})

    return {
        "fields": {
            "camera": camera,
            "gps": gps,
            "captured": str(captured_raw) if captured_raw else None,
            "editing_software": str(software) if editor else None,
            "resolution": f"{width} x {height}",
            "color_profile": profile,
        },
        "gps_present": gps is not None,
        "findings": findings,
        "score": m_score,
        "points": [{"finding": f, "points": p} for f, p in points],
        "ai_clue": s_meta,
        "shared_image_flag": shared["flag"],
        "flag_signals": shared["signals"],
    }
```

### Reading the main function in sections

1. **Open and read.** The `with` block opens the image, reads everything needed, and closes the file automatically. We never keep the file open.
2. **Pull out the tags** by their hex numbers. `exif.get(0x010F)` returns the value or `None` if the tag is missing.
3. **Detect editor and AI signatures** by searching for the keywords listed in `config.py`. Adding a new editor name later means editing the config list only.
4. **Time mismatch.** We compare the capture time with the modification time stored *inside* the EXIF. We do not use the file system time, because that changes the moment a file is uploaded, so it would always look suspicious.
5. **Score M.** Each warning sign adds the points from the config, and `min(100, ...)` caps the total. Keeping the list of `points` lets the report explain exactly why the score is what it is (explainability, SRS FR-9.5).
6. **AI clue.** An AI-tool name gives 1.0. A shared image gets a neutral 0.3, because missing data is expected there. No EXIF at all gives 0.6. Full camera data gives 0.0.
7. **Findings** are short messages with a tag (PRIVACY, OK, WARN, INFO). Your frontend already shows these tags in the Metadata card.
8. **Return a dictionary** with a fixed shape. Other code depends on that shape, so treat it as a contract.

### Connect it to the API (temporary route)

In `app/api/routes.py` add this import at the top:

```python
from app.engines.metadata import analyze_metadata
```

and this route at the bottom:

```python
# Temporary development route: lets you see the engine output in /docs.
# Remove it when the orchestrator (lesson 12) runs the engines.
@router.get("/dev/metadata/{session_id}")
def dev_metadata(session_id: str):
    session = _session_or_404(session_id)
    return analyze_metadata(Path(session["path"]), session["original_filename"])
```

### Check by hand (this is the fun part)

1. Upload a photo taken with your own phone through `/docs`. Then call `GET /api/v1/dev/metadata/{session_id}` with the session ID. Read the output: is your camera model there? Is GPS present? (Phones only write GPS if location is on for the camera.)
2. Send the same photo to yourself on WhatsApp, download it again, and upload that copy. Compare the two outputs. The camera data is gone and the Shared-Image Flag should be `true`. You have just seen, with your own eyes, the limitation your SRS Section 7 describes. Keep both files: they are the start of your test set in lesson 16.

### Tests for the engine

First add this helper to `tests/conftest.py` (below `image_bytes`):

```python
def make_image(path, size=(800, 600), fmt="JPEG", exif=None, **save_kwargs):
    img = Image.new("RGB", size, (120, 140, 160))
    kwargs = dict(save_kwargs)
    if exif is not None:
        kwargs["exif"] = exif
    img.save(path, fmt, **kwargs)
    return path
```

Then create `tests/test_metadata.py`:

```python
from PIL import Image

from app.engines.metadata import analyze_metadata
from tests.conftest import make_image


def camera_exif(software=None, gps=False, captured="2026:01:04 14:22:00",
                modified=None):
    exif = Image.Exif()
    exif[0x010F] = "Xiaomi"
    exif[0x0110] = "Redmi Note 12"
    if software:
        exif[0x0131] = software
    if modified:
        exif[0x0132] = modified
    exif.get_ifd(0x8769)[0x9003] = captured
    if gps:
        g = exif.get_ifd(0x8825)
        g[1], g[2] = "N", (9.0, 55.0, 52.0)
        g[3], g[4] = "E", (76.0, 16.0, 2.0)
    return exif


def test_clean_camera_photo(tmp_path):
    p = make_image(tmp_path / "a.jpg", exif=camera_exif())
    r = analyze_metadata(p, "a.jpg")
    assert r["score"] == 0
    assert r["fields"]["camera"] == "Xiaomi Redmi Note 12"
    assert r["ai_clue"] == 0.0
    assert r["shared_image_flag"] is False
    assert r["gps_present"] is False


def test_gps_is_a_privacy_finding_not_a_risk_point(tmp_path):
    p = make_image(tmp_path / "a.jpg", exif=camera_exif(gps=True))
    r = analyze_metadata(p, "a.jpg")
    assert r["gps_present"] is True
    assert abs(r["fields"]["gps"]["latitude"] - 9.9311) < 0.001
    assert abs(r["fields"]["gps"]["longitude"] - 76.2672) < 0.001
    assert r["score"] == 0
    assert any(f["tag"] == "PRIVACY" for f in r["findings"])


def test_editing_software_adds_40(tmp_path):
    p = make_image(tmp_path / "a.jpg", exif=camera_exif(software="Adobe Photoshop 25.0"))
    assert analyze_metadata(p, "a.jpg")["score"] == 40


def test_editor_and_time_mismatch_give_60(tmp_path):
    exif = camera_exif(software="Adobe Photoshop 25.0", modified="2026:02:10 09:00:00")
    p = make_image(tmp_path / "a.jpg", exif=exif)
    assert analyze_metadata(p, "a.jpg")["score"] == 60


def test_ai_generator_in_software_tag(tmp_path):
    exif = Image.Exif()
    exif[0x0131] = "Stable Diffusion 1.5"
    p = make_image(tmp_path / "a.jpg", exif=exif)
    r = analyze_metadata(p, "a.jpg")
    assert r["ai_clue"] == 1.0
    assert r["score"] >= 60


def test_no_metadata_adds_15_when_not_shared(tmp_path):
    p = make_image(tmp_path / "a.jpg", size=(1234, 777))
    r = analyze_metadata(p, "holiday.jpg")
    assert r["shared_image_flag"] is False
    assert r["score"] == 15
    assert r["ai_clue"] == 0.6


def test_shared_image_flag_removes_the_15_points(tmp_path):
    p = make_image(tmp_path / "a.jpg", size=(1234, 777))
    r = analyze_metadata(p, "IMG-20260104-WA0012.jpg")
    assert r["shared_image_flag"] is True
    assert "S3" in r["flag_signals"]
    assert r["score"] == 0
    assert r["ai_clue"] == 0.3


def test_size_rule_checks_either_side(tmp_path):
    p = make_image(tmp_path / "a.jpg", size=(1080, 1350))   # Instagram portrait
    assert analyze_metadata(p, "photo.jpg")["shared_image_flag"] is True
    p2 = make_image(tmp_path / "b.jpg", size=(1234, 777))
    assert analyze_metadata(p2, "photo.jpg")["shared_image_flag"] is False


def test_camera_original_is_never_flagged(tmp_path):
    # S1 is required: a photo with camera data is not a shared copy
    p = make_image(tmp_path / "a.jpg", size=(1600, 1200), exif=camera_exif())
    r = analyze_metadata(p, "IMG-20260104-WA0012.jpg")
    assert r["shared_image_flag"] is False
```

Run `python -m pytest -q`. Notice that every number in these tests (40, 60, 15, 0.3) comes straight from your SRS tables. If a test fails, either the code or the SRS is wrong, and now you know which one to look at.

### Exercise

Work out by hand the decimal GPS position for 76 degrees 16 minutes 2 seconds East, then compare it with `76.2672` in the test. Then add `"fotor"` to `EDITING_KEYWORDS` in the config and write a test that uses it.

**Viva questions:** What is EXIF and why does it matter for both forensics and privacy? Why is GPS not part of the Metadata Risk Score? Why does the Shared-Image Flag require S1?

---

## Lesson 7: The scoring formulas

**Goal:** turn the formulas in your SRS Section 6 into code, and prove with tests that the code gives the same numbers as your worked examples.

### Concepts first

- **Engines measure, scoring decides.** An engine answers a question about the image ("how many blocks look edited?"). The scoring module takes those answers and applies the formulas. Keeping them apart means you can change a weight without touching any image code.
- **Pure functions.** Every function in `scoring.py` takes numbers in and gives a number out. It reads no files, calls no network and uses no randomness. The same input always gives the same output, so testing is easy and exact.
- **Reliability factor `r`.** Each engine's weight is multiplied by `r`: 1 means normal, 0.5 means the result is known to be weak (for example ELA on a shared image), 0 means the engine failed or had nothing to analyse. The **effective weight** is `w_eff = r x w`.
- **Dividing by the sum of effective weights** is what lets the score still work when an engine is missing. If OCR is unavailable, its weight simply drops out and the others share the 100%.
- **The probabilistic OR** (privacy risk): `R = 100 x [1 - product of (1 - severity x confidence)]`. Think of coin flips: each sensitive item is a coin with a chance of being a real problem, and R is the chance that at least one lands "problem". It never passes 100 and every extra item raises it.

### Part A: imports and bands (app/scoring/scoring.py)

```python
from dataclasses import dataclass
from math import prod
from typing import Optional

from app import config


def risk_level(authenticity: float) -> str:
    if authenticity >= 76:
        return "Likely Authentic"
    if authenticity >= 51:
        return "Low Concern"
    if authenticity >= 26:
        return "Moderate Concern"
    return "High Concern"


def privacy_band(risk: float) -> str:
    if risk <= 30:
        return "Low"
    if risk <= 60:
        return "Moderate"
    if risk <= 85:
        return "High"
    return "Critical"


def confidence_level(c: float) -> str:
    if c >= 0.8:
        return "High"
    if c >= 0.5:
        return "Medium"
    return "Low"
```

These turn a number into the label your screen shows. The cut-offs come from SRS FR-9.3, FR-4.7 and Section 6.7.

### Part B: the sub-score formulas

```python
def forensic_score(unusual_block_fraction: float, double_compression: bool,
                   contradiction: bool) -> float:
    """F = 100 x (0.5 x E_score + 0.3 x Q + 0.2 x X)"""
    e_score = min(1.0, unusual_block_fraction / config.ELA_UNUSUAL_BLOCK_FRACTION_FOR_MAX)
    w = config.FORENSIC_WEIGHTS
    return 100 * (w["ela"] * e_score
                  + w["double_compression"] * (1 if double_compression else 0)
                  + w["contradiction"] * (1 if contradiction else 0))


def ocr_consistency(invalid_words: int, total_words: int) -> Optional[float]:
    """O = 100 x invalid / total. Returns None (unavailable) if too few words."""
    if total_words < config.OCR_MIN_WORDS:
        return None
    return 100 * invalid_words / total_words


def ai_probability(clues: dict) -> Optional[float]:
    """P_AI = 100 x weighted mix of the clues that are available (0..1 each)."""
    available = {k: v for k, v in clues.items() if v is not None}
    if not available:
        return None
    total_w = sum(config.AI_CLUE_WEIGHTS[k] for k in available)
    return 100 * sum(config.AI_CLUE_WEIGHTS[k] * v for k, v in available.items()) / total_w


def ai_confidence(clues: dict) -> str:
    """High: 3+ clues and spread < 0.3. Medium: 2+ clues. Low otherwise."""
    available = [v for v in clues.values() if v is not None]
    if len(available) >= 3 and (max(available) - min(available)) < 0.3:
        return "High"
    if len(available) >= 2:
        return "Medium"
    return "Low"
```

**Reading them:**

- In `forensic_score`, `min(1.0, fraction / 0.10)` turns "fraction of unusual blocks" into a 0 to 1 signal that reaches its maximum at 10%. Then the three parts are mixed with the weights 0.5, 0.3 and 0.2 and multiplied by 100.
- `ocr_consistency` returns `None` when there are fewer than 5 words. `None` is how the code says "unavailable", and it is different from 0, which would mean "perfectly clean text".
- `ai_probability` first keeps only the clues that are not `None`, then divides by the sum of *their* weights. That is the "drop it and rescale" rule from SRS Section 6.6.
- `ai_confidence` is high only when several clues exist **and** agree (their highest and lowest values differ by less than 0.3).

### Part C: the authenticity score

```python
@dataclass
class EngineInput:
    score: Optional[float]            # 0..100, higher = more suspicious. None = unavailable
    reliability: float = 1.0          # r: 1 normal, 0.5 weak, 0 unavailable
    high_confidence: bool = True      # used for the overall confidence C


def authenticity(engines: dict) -> dict:
    """A = 100 - sum(w_eff x score) / sum(w_eff), with w_eff = r x w."""
    weights = config.WEIGHTS
    effective = {}
    for name, w in weights.items():
        e = engines.get(name)
        if e is None or e.score is None or e.reliability <= 0:
            continue
        effective[name] = w * e.reliability

    unavailable = [n for n in weights if n not in effective]
    total = sum(effective.values())
    if total == 0:
        return {"score": None, "risk_level": None, "confidence": "Low",
                "confidence_value": 0.0, "contributions": [],
                "unavailable_engines": unavailable}

    suspicion = sum(effective[n] * engines[n].score for n in effective) / total
    a = 100 - suspicion

    # overall confidence C: original weights of engines with r == 1 and high confidence
    good = sum(weights[n] for n in effective
               if engines[n].reliability >= 1 and engines[n].high_confidence)
    c = good / sum(weights.values())

    contributions = [
        {
            "engine": n,
            "score": round(engines[n].score, 2),
            "effective_weight": round(effective[n] / total, 4),
            "contribution": round(effective[n] * engines[n].score / total, 2),
        }
        for n in effective
    ]
    return {
        "score": round(a, 2),
        "risk_level": risk_level(a),
        "confidence": confidence_level(c),
        "confidence_value": round(c, 2),
        "contributions": contributions,
        "unavailable_engines": unavailable,
    }
```

**What is a dataclass?** `EngineInput` is a small container with three named fields. The `@dataclass` decorator writes the boilerplate for you, so you can write `EngineInput(24)` or `EngineInput(24, reliability=0.5)`.

**Walking through the function with Example 1** (F = 24, P\_AI = 12, M = 0, O = 5, all with r = 1):

1. The loop builds `effective`: each engine's weight times its `r`. Here that is just the four weights. An engine that is missing, has no score or has `r` of 0 is skipped and later appears in `unavailable`.
2. `total` is the sum of the effective weights, here 1.0.
3. `suspicion = 0.35x24 + 0.30x12 + 0.20x0 + 0.15x5 = 12.75`, divided by 1.0.
4. `a = 100 - 12.75 = 87.25`, which `risk_level` labels Likely Authentic.
5. Confidence `c` counts the original weights of engines that ran normally with a high-confidence result. All four did, so `c = 1.0`, which is High.
6. `contributions` is the explainability list your report shows: how many suspicion points each engine added.

### Part D: the privacy risk

```python
def privacy_risk(items: list) -> dict:
    """R = 100 x [1 - product(1 - severity x confidence)].

    items: list of {"type": "face", "confidence": 0.94}. Count a plate once even if
    both the detector and OCR found it (FR-4.2) before calling this function.
    """
    terms = [config.PRIVACY_SEVERITY[i["type"]] * i["confidence"] for i in items]
    r = 100 * (1 - prod(1 - t for t in terms)) if terms else 0.0
    return {"score": round(r, 1), "band": privacy_band(r)}
```

`prod` multiplies a whole list together. For a face (0.6 x 0.9 = 0.54) and a plate (0.5 x 0.8 = 0.40) the product is `(1 - 0.54) x (1 - 0.40) = 0.276`, so `R = 100 x (1 - 0.276) = 72.4`. With no items the list is empty and R is 0.

### The tests (tests/test\_scoring.py)

```python
import pytest

from app.scoring.scoring import (
    EngineInput, ai_confidence, ai_probability, authenticity, forensic_score,
    ocr_consistency, privacy_risk, risk_level, privacy_band,
)


def test_forensic_score_example():
    # 4.8% unusual blocks, saved once, no contradiction -> F = 24
    assert forensic_score(0.048, False, False) == pytest.approx(24.0)


def test_forensic_score_maximum():
    assert forensic_score(0.30, True, True) == pytest.approx(100.0)


def test_ocr_consistency():
    assert ocr_consistency(1, 20) == pytest.approx(5.0)
    assert ocr_consistency(2, 4) is None          # fewer than 5 words -> unavailable


def test_ai_probability_example():
    clues = {"classifier": 0.15, "metadata": 0.0, "ela": 0.2, "ocr": 0.05}
    assert ai_probability(clues) == pytest.approx(12.0)


def test_ai_probability_drops_unavailable_clue():
    clues = {"classifier": 0.5, "metadata": 0.5, "ela": 0.5, "ocr": None}
    assert ai_probability(clues) == pytest.approx(50.0)
    assert ai_probability({"classifier": None}) is None


def test_ai_confidence_levels():
    assert ai_confidence({"classifier": 0.2, "metadata": 0.1, "ela": 0.2, "ocr": 0.1}) == "High"
    assert ai_confidence({"classifier": 0.2, "metadata": 0.9, "ela": None, "ocr": None}) == "Medium"
    assert ai_confidence({"classifier": 0.2, "metadata": None, "ela": None, "ocr": None}) == "Low"


def test_authenticity_example_1():
    result = authenticity({
        "forensics": EngineInput(24),
        "ai": EngineInput(12),
        "metadata": EngineInput(0),
        "ocr": EngineInput(5),
    })
    assert result["score"] == pytest.approx(87.25)
    assert result["risk_level"] == "Likely Authentic"
    assert result["confidence"] == "High"
    assert result["unavailable_engines"] == []


def test_authenticity_example_2_shared_image():
    result = authenticity({
        "forensics": EngineInput(24, reliability=0.5),
        "ai": EngineInput(12),
        "metadata": EngineInput(0, reliability=0.5),
        "ocr": EngineInput(5),
    })
    assert result["score"] == pytest.approx(88.21, abs=0.01)
    assert result["confidence_value"] == pytest.approx(0.45)
    assert result["confidence"] == "Low"


def test_unavailable_engine_is_left_out():
    result = authenticity({
        "forensics": EngineInput(24),
        "ai": EngineInput(12),
        "metadata": EngineInput(0),
        "ocr": EngineInput(None),
    })
    assert "ocr" in result["unavailable_engines"]
    assert result["score"] == pytest.approx(100 - (0.35 * 24 + 0.30 * 12) / 0.85, abs=0.01)


def test_no_engines_gives_no_score():
    assert authenticity({})["score"] is None


def test_privacy_risk_example_in_section_6_8():
    result = privacy_risk([{"type": "face", "confidence": 0.9},
                           {"type": "plate", "confidence": 0.8}])
    assert result["score"] == pytest.approx(72.4)
    assert result["band"] == "High"


def test_privacy_risk_example_1():
    items = [
        {"type": "gps", "confidence": 1.0},
        {"type": "id_document", "confidence": 0.79},
        {"type": "face", "confidence": 0.94},
        {"type": "face", "confidence": 0.88},
        {"type": "plate", "confidence": 0.91},
        {"type": "qr", "confidence": 0.86},
        {"type": "phone", "confidence": 0.90},
        {"type": "name", "confidence": 0.90},
        {"type": "address", "confidence": 0.58},
    ]
    result = privacy_risk(items)
    assert result["score"] == pytest.approx(99.8)
    assert result["band"] == "Critical"


def test_privacy_risk_nothing_found():
    assert privacy_risk([])["score"] == 0


@pytest.mark.parametrize("a,expected", [
    (100, "Likely Authentic"), (76, "Likely Authentic"), (75, "Low Concern"),
    (51, "Low Concern"), (50, "Moderate Concern"), (26, "Moderate Concern"),
    (25, "High Concern"), (0, "High Concern"),
])
def test_risk_levels(a, expected):
    assert risk_level(a) == expected


@pytest.mark.parametrize("r,expected", [
    (0, "Low"), (30, "Low"), (31, "Moderate"), (60, "Moderate"),
    (61, "High"), (85, "High"), (86, "Critical"), (100, "Critical"),
])
def test_privacy_bands(r, expected):
    assert privacy_band(r) == expected
```

Run `python -m pytest -q`. Every test should pass.

**What `pytest.approx` is:** computers store decimals with tiny rounding errors (0.1 + 0.2 is not exactly 0.3). `approx` says "equal, apart from a tiny difference". **What `parametrize` is:** it runs one test function many times with different input pairs, which is a compact way to test every boundary of a band.

### Why these tests matter for your viva

The tests reproduce your SRS worked examples: Example 1 gives 87.25, the shared copy in Example 2 gives 88.2 with Low confidence, and the privacy example gives 99.8. You can say: "The formulas in my report are implemented in code, and automated tests check that the code gives exactly the numbers in the report." Few student projects can say that.

### Exercise

Before you run the tests, work out Example 2 on paper: effective weights 0.175, 0.30, 0.10 and 0.15, sum 0.725, then the suspicion and the confidence `(0.30 + 0.15) / 1.00`. Then check your answer against the test. After that, change `"forensics": 0.35` to `0.40` and `"ocr": 0.15` to `0.10` in `config.py` and see which tests fail. This is exactly what will happen when you tune the weights in lesson 16.

**Viva questions:** Why are the scoring functions kept separate from the engines? What does the reliability factor do, and why divide by the sum of effective weights? Why can the privacy risk never go above 100?

---

## Where you are now

If you followed lessons 1 to 7, your `backend` folder has a running API that accepts uploads, a working metadata engine, and all scoring formulas with passing tests. That is the base of the whole system. The remaining lessons add the other engines (each one is a new file in `engines/` that returns a dictionary, exactly like the metadata engine) and then connect them.

### What comes next

| Lesson | What you will learn | What you need to install |
| --- | --- | --- |
| 8 | OCR: reading text, finding phone numbers, emails and vehicle numbers with regular expressions, masking values | The Tesseract program for Windows, plus the Malayalam language file |
| 9 | ELA and forensics: re-saving an image, measuring differences with NumPy, finding unusual blocks, making the heat map | NumPy |
| 10 | Privacy detection: faces, QR codes, plates and ID cards | OpenCV and a detection model |
| 11 | The AI classifier with a HuggingFace model | transformers and torch (a large download) |
| 12 | The orchestrator and live progress with server-sent events | Nothing new |
| 13 to 15 | Report, sanitize, database and cleanup | Possibly MongoDB |
| 16 | Building your test set, tuning the weights, measuring accuracy | Nothing new |

When you have finished lesson 7 and all tests pass, tell me **next** and I will add Lesson 8 (OCR) to this same guide. If a lesson does not work for you, paste the exact error message and I will help you fix it before you move on.
