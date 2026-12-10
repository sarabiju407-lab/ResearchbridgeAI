from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from requests import HTTPError, RequestException

from app.config import settings
from app.models import SearchRequest, IngestRequest, SimilarRequest
from app.services.openalex import search_works, get_work
from app.services.ai import extract_tlc
from app.services.embeddings import embed_text
from app.services import graph

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    graph.close_driver()

app = FastAPI(title=settings.APP_NAME, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "ResearchBridge AI API is running", "docs": "/docs"}

@app.get("/health")
def health():
    result = {"api": "ok", "neo4j": "not_checked"}
    try:
        graph.verify_connection()
        result["neo4j"] = "connected"
    except Exception as exc:
        result["neo4j"] = f"unavailable: {type(exc).__name__}"
    return result

@app.post("/search")
def search(request: SearchRequest):
    try:
        return {"results": search_works(request.query, request.per_page)}
    except RequestException as exc:
        raise HTTPException(status_code=502, detail=f"OpenAlex request failed: {exc}")

@app.post("/ingest")
def ingest(request: IngestRequest):
    try:
        paper = get_work(request.openalex_id)
        if not paper["abstract"]:
            raise HTTPException(status_code=422, detail="This OpenAlex record has no abstract.")
        tlc = extract_tlc(paper["abstract"])
        embedding = embed_text(paper["abstract"])
        graph.save_paper(paper, tlc, embedding, request.workspace_id)
        return {"message": "Paper ingested successfully", "paper": paper, "tlc": tlc}
    except HTTPException:
        raise
    except HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAlex error: {exc}")
    except RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Local Ollama service error: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {type(exc).__name__}: {exc}")

@app.get("/graph/{workspace_id}")
def graph_data(workspace_id: str):
    try:
        return graph.get_graph(workspace_id)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {exc}")

@app.get("/paper/{paper_id}")
def paper_detail(paper_id: str, workspace_id: str = "default"):
    try:
        result = graph.get_paper(paper_id, workspace_id)
        if not result:
            raise HTTPException(status_code=404, detail="Paper not found in this workspace.")
        result.pop("embedding", None)
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {exc}")

@app.post("/similar")
def similar(request: SimilarRequest):
    try:
        vector = embed_text(request.query)
        results = graph.similar_papers(vector, request.workspace_id, request.limit)
        return {"results": results}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Semantic search failed: {exc}")
