from html import escape
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from .rag import DOCS, EMBED_MODEL, build_chunks, docs_stamp, index_chunks, retrieve

SLUG = "rag-handbook"
router = APIRouter(prefix=f"/analogies/{SLUG}", tags=[SLUG])

CHAT_MODEL = "gemini-2.5-flash"
ALLOWED = {"library.md", "mess.md", "hostel.md"}
_stores = {}


class AskIn(BaseModel):
    question: str
    api_key: str = Field(min_length=8)
    k: int = 3
    temperature: float = 0


def get_store(api_key: str):
    stamp = docs_stamp()
    cached = _stores.get(api_key)
    if cached and cached["stamp"] == stamp:
        return cached["store"]
    client = genai.Client(api_key=api_key)
    chunks = build_chunks()
    if not chunks:
        raise HTTPException(status_code=500, detail="No files in docs/.")
    store = index_chunks(client, chunks)
    _stores[api_key] = {"stamp": stamp, "store": store}
    return store


def app_origin(from_app: str | None) -> str:
    if not from_app:
        return ""
    parsed = urlparse(from_app)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}/"


@router.get("/health")
def health():
    return {
        "ok": True,
        "slug": SLUG,
        "chunks_on_disk": len(build_chunks()),
        "chat_model": CHAT_MODEL,
        "embedding_model": EMBED_MODEL,
        "files": sorted(ALLOWED),
    }


@router.get("/circulars/{name}")
def circular(name: str, from_app: str | None = Query(None, alias="from")):
    if name not in ALLOWED:
        raise HTTPException(status_code=404, detail="Unknown circular")
    path = DOCS / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File missing")
    body = escape(path.read_text(encoding="utf-8"))
    back = app_origin(from_app)
    back_href = escape(back, quote=True) if back else "#"
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{escape(name)}</title>
  <style>
    :root {{ font-family: "Segoe UI", system-ui, sans-serif; }}
    body {{ margin: 0; background: #f4f1ea; color: #12202b; }}
    .topbar {{
      position: sticky; top: 0; z-index: 10;
      display: flex; align-items: center; gap: 14px;
      background: #12202b; color: #eef4f6;
      padding: 12px 16px;
    }}
    .back {{
      display: inline-flex; align-items: center; gap: 8px;
      color: #fff; background: #0f6a63; text-decoration: none;
      font-weight: 700; font-size: 0.92rem;
      padding: 8px 12px; border-radius: 8px;
    }}
    .back:hover {{ background: #0c5852; }}
    .topbar span {{ font-size: 0.9rem; color: #c5d5de; }}
    main {{ max-width: 720px; margin: 0 auto; padding: 24px 16px 48px; }}
    h1 {{ font-size: 1.2rem; margin: 0 0 8px; }}
    .lead {{ color: #3d4f5c; margin: 0 0 16px; }}
    pre {{
      white-space: pre-wrap; background: #fff; padding: 16px;
      border-radius: 10px; line-height: 1.55; border: 1px solid #d7e0e6;
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <a class="back" id="back" href="{back_href}">← Back to app</a>
    <span>Simple RAG application</span>
  </header>
  <main>
    <h1>Circular on disk: {escape(name)}</h1>
    <p class="lead">This is the exact file RAG indexes. It is not Gemini training memory.</p>
    <pre>{body}</pre>
  </main>
  <script>
    (function () {{
      var link = document.getElementById("back");
      if (link.getAttribute("href") !== "#") return;
      link.addEventListener("click", function (e) {{
        e.preventDefault();
        if (window.history.length > 1) window.history.back();
        else window.close();
      }});
    }})();
  </script>
</body>
</html>"""
    return HTMLResponse(html)


@router.post("/ask")
def ask(body: AskIn):
    k = max(1, min(body.k, 8))
    temperature = 0 if body.temperature < 0 else min(body.temperature, 1)
    try:
        client = genai.Client(api_key=body.api_key)
        store = get_store(body.api_key)
        hits = retrieve(client, store, body.question, k=k)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Gemini or retrieval failed: {exc}") from exc

    context = "\n\n".join(
        f"[{i}] ({h['source']}) {h['text']}" for i, h in enumerate(hits, start=1)
    )
    try:
        out = client.models.generate_content(
            model=CHAT_MODEL,
            contents=f"Context:\n{context}\n\nQuestion: {body.question}",
            config=types.GenerateContentConfig(
                temperature=temperature,
                system_instruction=(
                    "You are a college handbook clerk. "
                    "Use ONLY the context. If the context is silent, say you do not know. "
                    "Do not use world knowledge. "
                    "Cite passage numbers like [1]. Do not invent fees. "
                    "Write plain sentences or a simple dashed list. "
                    "Do not use markdown bold, asterisks, or headings."
                ),
            ),
        )
        answer = out.text
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Gemini chat failed: {exc}") from exc

    return {
        "answer": answer,
        "sources": [{"id": h["id"], "source": h["source"], "text": h["text"]} for h in hits],
        "k": k,
        "temperature": temperature,
        "chat_model": CHAT_MODEL,
        "embedding_model": EMBED_MODEL,
    }
