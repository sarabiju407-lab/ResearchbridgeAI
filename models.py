from pydantic import BaseModel, Field
from typing import Optional, List

class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    per_page: int = Field(default=10, ge=1, le=25)

class IngestRequest(BaseModel):
    openalex_id: str
    workspace_id: str = "default"

class SimilarRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    workspace_id: str = "default"
    limit: int = Field(default=5, ge=1, le=20)

class PaperSummary(BaseModel):
    id: str
    title: str
    publication_year: Optional[int] = None
    doi: Optional[str] = None
    authors: List[str] = []
    abstract: str = ""
