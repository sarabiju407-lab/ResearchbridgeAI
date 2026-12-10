from neo4j import GraphDatabase
from app.config import settings

_driver = None

def driver():
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
    return _driver

def verify_connection():
    driver().verify_connectivity()

def close_driver():
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None

def save_paper(paper: dict, tlc: dict, embedding: list, workspace_id: str):
    query = """
    MERGE (w:Workspace {id: $workspace_id})
    MERGE (p:Paper {id: $paper.id})
    SET p.title = $paper.title,
        p.year = $paper.publication_year,
        p.doi = $paper.doi,
        p.abstract = $paper.abstract,
        p.theory = $tlc.theory,
        p.limitations = $tlc.limitations,
        p.conclusion = $tlc.conclusion,
        p.embedding = $embedding,
        p.stub = false
    MERGE (p)-[:BELONGS_TO]->(w)
    WITH p
    UNWIND $paper.authors AS author_name
      MERGE (a:Author {name: author_name})
      MERGE (p)-[:WRITTEN_BY]->(a)
    WITH p
    UNWIND $paper.referenced_works AS ref_id
      MERGE (c:Paper {id: ref_id})
      ON CREATE SET c.title = 'Not yet ingested', c.stub = true
      MERGE (p)-[:CITES]->(c)
    RETURN p.id AS id
    """
    with driver().session() as session:
        session.run(query, paper=paper, tlc=tlc, embedding=embedding,
                    workspace_id=workspace_id).consume()

def get_graph(workspace_id: str):
    query = """
    MATCH (p:Paper)-[:BELONGS_TO]->(:Workspace {id: $workspace_id})
    OPTIONAL MATCH (p)-[r:CITES]->(c:Paper)
    RETURN p, collect({id: c.id, title: c.title, stub: c.stub}) AS citations
    LIMIT 250
    """
    nodes, edges, seen = [], [], set()
    with driver().session() as session:
        records = session.run(query, workspace_id=workspace_id)
        for record in records:
            p = dict(record["p"])
            pid = p.get("id")
            if pid not in seen:
                nodes.append({"id": pid, "name": p.get("title", pid), "stub": p.get("stub", False)})
                seen.add(pid)
            for citation in record["citations"]:
                if citation and citation.get("id"):
                    cid = citation["id"]
                    if cid not in seen:
                        nodes.append({"id": cid, "name": citation.get("title") or cid,
                                      "stub": citation.get("stub", True)})
                        seen.add(cid)
                    edges.append({"source": pid, "target": cid})
    return {"nodes": nodes, "links": edges}

def get_paper(paper_id: str, workspace_id: str):
    query = """
    MATCH (p:Paper {id: $paper_id})-[:BELONGS_TO]->(:Workspace {id: $workspace_id})
    RETURN p
    """
    with driver().session() as session:
        record = session.run(query, paper_id=paper_id, workspace_id=workspace_id).single()
        return dict(record["p"]) if record else None

def similar_papers(vector: list, workspace_id: str, limit: int):
    # Portable fallback: calculate cosine similarity in Python for workspace papers.
    # This works without requiring a Neo4j vector index to be pre-created.
    query = """
    MATCH (p:Paper)-[:BELONGS_TO]->(:Workspace {id: $workspace_id})
    WHERE p.embedding IS NOT NULL
    RETURN p.id AS id, p.title AS title, p.embedding AS embedding
    """
    import numpy as np
    matches = []
    with driver().session() as session:
        for row in session.run(query, workspace_id=workspace_id):
            candidate = np.asarray(row["embedding"], dtype=float)
            target = np.asarray(vector, dtype=float)
            denom = np.linalg.norm(candidate) * np.linalg.norm(target)
            score = float(np.dot(candidate, target) / denom) if denom else 0.0
            matches.append({"id": row["id"], "title": row["title"], "similarity": round(score, 4)})
    return sorted(matches, key=lambda x: x["similarity"], reverse=True)[:limit]
