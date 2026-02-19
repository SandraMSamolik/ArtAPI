from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class Provenance(BaseModel):
    """Provenance data for an artwork"""
    acquisition_date: Optional[str] = None
    former_owners: Optional[List[str]] = None
    exhibition_history: Optional[List[str]] = None
    conservation_notes: Optional[str] = None
    legal_status: Optional[str] = None
    source_url: Optional[str] = None
    raw_data: Optional[Dict[str, Any]] = None


class Painting(BaseModel):
    """Data model for a painting"""
    id: str
    title: str
    artist: str
    date: Optional[int] = None  # Year created
    date_range: Optional[str] = None  # e.g., "1850-1870"
    object_type: str  # Type of object (painting, print, etc.)
    medium: Optional[str] = None
    dimensions: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    provenance: Optional[Provenance] = None
    source_museum: str  # Which museum API this came from
    source_url: str  # Direct link to object on museum website
    keywords: Optional[List[str]] = None
    century: Optional[int] = None  # 19 or 20 for 19th/20th century


class SearchQuery(BaseModel):
    """Search query parameters"""
    query: str
    artist: Optional[str] = None
    title: Optional[str] = None
    start_year: Optional[int] = 1800
    end_year: Optional[int] = 1999
    object_type: Optional[str] = "painting"
    focus_on_provenance: bool = True
    search_all_apis: bool = True


class SearchResults(BaseModel):
    """Aggregated search results"""
    query: str
    total_results: int
    results: List[Painting]
    search_duration: float  # seconds
    apis_searched: List[str]
    filtered_count: int  # Results matching 19th-20th century filter
