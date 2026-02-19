"""
Base API Client for all museum APIs
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from models import Painting
import requests
from utils import extract_year, is_19th_20th_century, get_century, normalize_object_type


class BaseAPIClient(ABC):
    """Abstract base class for all museum API clients"""
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = requests.Session()
    
    @abstractmethod
    def search(self, query: str, **kwargs) -> List[Painting]:
        """Search for paintings. Must be implemented by subclasses"""
        pass
    
    @abstractmethod
    def get_provenance(self, object_id: str) -> Optional[Dict[str, Any]]:
        """Get provenance data for an object"""
        pass
    
    def filter_paintings(
        self,
        paintings: List[Painting],
        start_year: int = 1800,
        end_year: int = 1999,
        object_type: str = "painting",
        artist_query: Optional[str] = None
    ) -> List[Painting]:
        """Filter paintings by date range, object type, and optionally artist name"""
        from utils import artist_name_matches
        filtered = []

        from utils import parse_date_range

        for painting in paintings:
            # Determine date span for the painting
            year = painting.date
            start = None
            end = None

            if painting.date_range:
                s, e = parse_date_range(painting.date_range)
                start = s
                end = e

            if not year and (start or end):
                # prefer a single year if available
                year = start or end

            # If we have both start/end from a range, check overlap with requested range
            in_range = False
            if start and end:
                if not (end < start_year or start > end_year):
                    in_range = True
            elif year:
                in_range = (start_year <= year <= end_year)

            # If artist query provided, ensure artist matches first; if it doesn't,
            # skip the painting (preference to artist filtering over strict date)
            if artist_query and len(artist_query.strip()) > 1:
                if not artist_name_matches(painting.artist or '', artist_query):
                    continue

            # Include painting if date is in range OR if we couldn't determine dates
            # but the artist matched (or no artist filter provided)
            if in_range or not (year or start or end):
                filtered.append(painting)

        return filtered
    
    def close(self):
        """Close the session"""
        self.session.close()
