import re
import requests
from app.config import settings

def reconstruct_abstract(inverted_index):
    """Convert OpenAlex's abstract inverted index into readable text."""
    if not inverted_index:
        return ""
    words = {}
    for word, positions in inverted_index.items():
        for position in positions:
            words[position] = word
    return " ".join(words[i] for i in sorted(words))

def normalize_openalex_id(value: str) -> str:
    value = value.strip()
    if value.startswith("https://openalex.org/"):
        return value.rsplit("/", 1)[-1]
    return value

def search_works(query: str, per_page: int = 10):
    params = {"search": query, "per-page": per_page}
    if settings.OPENALEX_MAILTO:
        params["mailto"] = settings.OPENALEX_MAILTO
    response = requests.get(f"{settings.OPENALEX_URL}/works", params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    return [format_work(item) for item in data.get("results", [])]

def get_work(openalex_id: str):
    work_id = normalize_openalex_id(openalex_id)
    if not work_id.startswith("W"):
        raise ValueError("Use an OpenAlex work ID (for example W2741809807) or its OpenAlex URL.")
    params = {}
    if settings.OPENALEX_MAILTO:
        params["mailto"] = settings.OPENALEX_MAILTO
    response = requests.get(f"{settings.OPENALEX_URL}/works/{work_id}", params=params, timeout=30)
    response.raise_for_status()
    return format_work(response.json(), include_references=True)

def format_work(item, include_references=False):
    authors = []
    for authorship in item.get("authorships", []):
        author = authorship.get("author") or {}
        if author.get("display_name"):
            authors.append(author["display_name"])
    result = {
        "id": (item.get("id") or "").rsplit("/", 1)[-1],
        "title": item.get("title") or "Untitled",
        "publication_year": item.get("publication_year"),
        "doi": item.get("doi"),
        "authors": authors,
        "abstract": reconstruct_abstract(item.get("abstract_inverted_index")),
        "cited_by_count": item.get("cited_by_count", 0),
        "publication_date": item.get("publication_date"),
        "type": item.get("type"),
        "source_url": item.get("id"),
    }
    if include_references:
        result["referenced_works"] = [
            ref.rsplit("/", 1)[-1] for ref in item.get("referenced_works", [])
        ]
    return result
