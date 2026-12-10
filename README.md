# ResearchBridge AI

A local-AI academic research discovery prototype. It searches OpenAlex, extracts Theory / Limitations / Conclusion (TLC) from abstracts using a locally running Ollama model, creates semantic embeddings, and stores papers and citation relationships in Neo4j.

## Features in this starter version

- Search academic works through the OpenAlex API.
- Reconstruct abstracts from OpenAlex inverted-index data.
- Extract theory, limitations, conclusion and keywords with local Ollama.
- Generate 384-dimensional embeddings with `all-MiniLM-L6-v2`.
- Store papers, authors, workspaces and citation edges in Neo4j.
- Create citation stub nodes for referenced works that have not been ingested.
- Display a React interface and interactive citation graph.
- Keep LLM prompts and embeddings on the local machine.

## Architecture

```text
React + Vite
    |
    | HTTP / JSON
    v
FastAPI backend
    |             \
    |              \--> OpenAlex API (bibliographic metadata)
    |
    +--> Ollama / Qwen3:8b (local TLC extraction)
    |
    +--> Sentence Transformers / all-MiniLM-L6-v2 (local embeddings)
    |
    +--> Neo4j (papers, authors, citations, workspaces, vectors)
```

## Requirements

- Python 3.10 or newer
- Node.js 18 or newer
- Docker Desktop (recommended for Neo4j) or Neo4j Desktop
- Ollama installed locally
- Enough RAM / disk space for the selected local language model and embedding model

> Qwen3:8b can be demanding on memory. If your computer cannot run it comfortably, use a smaller Ollama model and change `OLLAMA_MODEL` in `backend/.env`.

## 1. Start Neo4j

From the project root:

```bash
docker compose up -d
```

Neo4j Browser: http://localhost:7474  
Bolt connection: `bolt://localhost:7687`

Default development credentials:
- Username: `neo4j`
- Password: `researchbridge123`

Change the password before using this outside a local development environment. If you change it, update `backend/.env` too.

## 2. Start Ollama

Install Ollama from https://ollama.com, then run:

```bash
ollama pull qwen3:8b
ollama serve
```

If Ollama is already running as a background service, you may not need the second command.

Check that the model is available:

```bash
ollama list
```

## 3. Configure and run the backend

Open a terminal in the project root:

```bash
cd backend
python -m venv .venv
```

Activate the environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and edit values if needed.

**Windows PowerShell**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux**
```bash
cp .env.example .env
```

Run the API:

```bash
uvicorn app.main:app --reload
```

API documentation: http://localhost:8000/docs  
Health check: http://localhost:8000/health

The first embedding-model use downloads the Hugging Face model. This is a one-time download; embeddings are then generated locally.

## 4. Run the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite URL shown in the terminal (normally http://localhost:5173).

## 5. Try the application

1. Search for a topic such as `neural networks in healthcare`.
2. Choose a result with an abstract.
3. Click **Analyse & save**.
4. Wait for the local model to extract TLC and for the paper to be saved.
5. Inspect the paper and refresh the knowledge graph.

You can also test the backend directly:

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query":"neural networks in healthcare","per_page":5}'
```

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API welcome |
| GET | `/health` | API and Neo4j status |
| POST | `/search` | Search OpenAlex |
| POST | `/ingest` | Extract TLC, embed and store a paper |
| GET | `/graph/{workspace_id}` | Get graph nodes and citation edges |
| GET | `/paper/{paper_id}?workspace_id=default` | Get ingested paper details |
| POST | `/similar` | Find semantically similar ingested papers |

## Important implementation notes

- OpenAlex is an external metadata source. Search requires an internet connection.
- Abstract text is sent to the locally running Ollama service, not to a hosted LLM API.
- The embedding model is downloaded from Hugging Face on first use, then runs locally.
- The initial semantic search implementation computes cosine similarity over stored embeddings in Python. A Neo4j HNSW vector index can be added as a performance enhancement once the basic workflow is verified.
- Workspace isolation is applied to graph retrieval and semantic matching. For a production multi-user system, paper identity and workspace relationships should be modelled with stricter tenant-scoped uniqueness and authorization.
- This is a starter implementation, not a security-audited production deployment.

## Current scope and next improvements

This starter establishes the main end-to-end pipeline. Recommended next steps:

1. Add automated tests and structured logging.
2. Add workspace creation and user authentication.
3. Add a Neo4j vector index and native vector query.
4. Add author and keyword graph relationships and richer graph filtering.
5. Add multi-paper synthesis and research-gap ranking.
6. Add export options and deployment configuration.

## License

Add the license required by your institution or team before public distribution.
