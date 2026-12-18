# Simple analogies — backend

FastAPI host for analogies that need a server. Frontend-only analogies never touch this repo except `POST /views`.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000/health

## Routes

| Path | Purpose |
|---|---|
| `POST /views` | Store name, email, analogy slug (from frontend Google sign-in) |
| `GET /views/summary` | Opens and unique people per analogy |
| `GET /analogies/rag-handbook/health` | RAG lab health |
| `POST /analogies/rag-handbook/ask` | Retrieve + Gemini |
| `GET /analogies/rag-handbook/circulars/{file}` | Handbook file in a new tab |

## Add a backend analogy

1. Copy `app/analogies/rag_handbook/` to `app/analogies/<slug_with_underscores>/`.
2. Set `router = APIRouter(prefix="/analogies/<kebab-slug>", ...)`.
3. `include_router` in `app/main.py`.
4. Point the Next.js analogy at `${API}/analogies/<kebab-slug>`.

Keep docs next to that analogy folder, not in a global pile.
