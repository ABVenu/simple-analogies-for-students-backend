from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.views import router as views_router
from app.analogies.rag_handbook.router import router as rag_handbook_router

# Add a new analogy backend:
# 1. Create app/analogies/<slug>/router.py with prefix="/analogies/<slug>"
# 2. include_router it here.

app = FastAPI(title="Simple analogies for students")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(views_router)
app.include_router(rag_handbook_router)


@app.get("/health")
def health():
    return {
        "ok": True,
        "analogies": ["rag-handbook"],
    }
