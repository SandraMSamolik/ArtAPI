"""
Smithsonian Collections Search Center API Client
No authentication required
API: https://api.si.edu/openaccess/api/v1.0
"""

from typing import List, Optional, Dict, Any
from models import Painting, Provenance
from api_clients.base_client import BaseAPIClient
from utils import extract_year, get_century
import requests


class SmithsonianClient(BaseAPIClient):
    """Client for Smithsonian Collections API"""
    
    BASE_URL = "https://api.si.edu/openaccess/api/v1.0"
    
    def __init__(self, api_key: str = None):
        super().__init__(timeout=10)
        self.museum_name = "Smithsonian Collections"
        # Prefer a real API key; fall back to DEMO_KEY for limited testing
        self.api_key = api_key or "DEMO_KEY"
    
    def search(self, query: str, start: int = 0, rows: int = 50, **kwargs) -> List[Painting]:
        """Search Smithsonian collections with pagination.

        Args:
            query: Search term
            start: Starting row offset for pagination
            rows: Number of rows to return (Smithsonian supports 'rows')
        """
        try:
            search_url = f"{self.BASE_URL}/search"

            params = {
                "q": query,
                "api_key": self.api_key,
                "start": start,
                "rows": rows
            }

            response = self.session.get(search_url, params=params, timeout=self.timeout)
            response.raise_for_status()

            data = response.json()
            results = data.get("response", {}).get("docs", [])

            paintings = []
            for result in results:
                painting = self._build_painting(result)
                if painting:
                    paintings.append(painting)

            return paintings

        except Exception as e:
            print(f"Error searching Smithsonian: {e}")
            return []

    def fetch_content_by_id(self, object_id: str) -> Optional[dict]:
        """Fetch specific content using the Smithsonian content endpoint.

        GET /content/:id?api_key=YOUR_API_KEY
        """
        try:
            url = f"{self.BASE_URL}/content/{object_id}"
            params = {"api_key": self.api_key}
            resp = self.session.get(url, params=params, timeout=self.timeout)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"Error fetching content by id {object_id}: {e}")
            return None

    def category_search(self, category: str, query: str, start: int = 0, rows: int = 50) -> List[dict]:
        """Search within a specific category (e.g., art_design).

        GET /category/:category/search?q=SEARCH_TERM&start=0&rows=10
        Returns a list of raw docs (not Painting objects).
        """
        try:
            url = f"{self.BASE_URL}/category/{category}/search"
            params = {"q": query, "api_key": self.api_key, "start": start, "rows": rows}
            resp = self.session.get(url, params=params, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", {}).get("docs", [])
        except Exception as e:
            print(f"Error performing category search ({category}): {e}")
            return []

    def terms(self, term_category: str) -> Optional[dict]:
        """Fetch metadata terms for a category (culture, object_type, topic)."""
        try:
            url = f"{self.BASE_URL}/terms/{term_category}"
            params = {"api_key": self.api_key}
            resp = self.session.get(url, params=params, timeout=self.timeout)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"Error fetching terms {term_category}: {e}")
            return None

    def stats(self) -> Optional[dict]:
        """Fetch statistics for CC0 objects and media."""
        try:
            url = f"{self.BASE_URL}/stats"
            params = {"api_key": self.api_key}
            resp = self.session.get(url, params=params, timeout=self.timeout)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"Error fetching stats: {e}")
            return None
    
    def _build_painting(self, result: Dict[str, Any]) -> Optional[Painting]:
        """Build Painting object from Smithsonian result"""
        try:
            title = result.get("title", "Unknown")
            object_type = result.get("type", "painting")
            if isinstance(object_type, list):
                object_type = object_type[0] if object_type else "painting"
            
            # Only accept if it's actually a painting or similar artwork
            if not self._is_valid_painting(object_type):
                return None
            
            date_str = result.get("date", "")
            year = extract_year(date_str)
            
            # Skip if no date
            if not year and not date_str:
                return None
            
            image_url = None
            if result.get("has_image"):
                image_url = f"https://ids.si.edu/ids/deliveryService?max_w=400&id={result.get('id', '')}"
            
            provenance = self._extract_provenance(result)
            
            painting = Painting(
                id=f"smithsonian_{result.get('id', '')}",
                title=title,
                artist=self._extract_artist(result),
                date=year,
                date_range=date_str,
                object_type=object_type,
                medium=result.get("material", None),
                dimensions=result.get("dimensions", None),
                description=result.get("description", ""),
                image_url=image_url,
                provenance=provenance,
                source_museum=self.museum_name,
                source_url=result.get("url", ""),
                century=get_century(year)
            )
            
            return painting
            
        except Exception as e:
            print(f"Error building painting from Smithsonian: {e}")
            return None
    
    def _is_valid_painting(self, obj_type: str) -> bool:
        """Check if object type is a valid painting"""
        if not obj_type:
            return False
        obj_type_lower = str(obj_type).lower()
        painting_keywords = ["painting", "oil", "watercolor", "acrylic", "tempera", "portrait", "landscape"]
        return any(keyword in obj_type_lower for keyword in painting_keywords)
    
    def _extract_artist(self, result: Dict[str, Any]) -> str:
        """Extract artist name from result"""
        if result.get("creator"):
            creator = result.get("creator")
            if isinstance(creator, list):
                return creator[0] if creator else "Unknown"
            return creator
        
        if result.get("artist"):
            return result.get("artist")
        
        return "Unknown"
    
    def _extract_provenance(self, result: Dict[str, Any]) -> Optional[Provenance]:
        """Extract provenance from Smithsonian result"""
        provenance_data = {}
        
        if result.get("acquisition"):
            provenance_data["acquisition"] = result.get("acquisition")
        
        if result.get("credit_line"):
            provenance_data["credit_line"] = result.get("credit_line")
        
        if provenance_data:
            return Provenance(
                source_url=result.get("url", ""),
                raw_data=provenance_data
            )
        
        return None
    
    def get_provenance(self, object_id: str) -> Optional[Dict[str, Any]]:
        """Get provenance for a specific object"""
        try:
            search_url = f"{self.BASE_URL}/search"
            params = {
                "q": f'id:"{object_id}"',
                "api_key": self.api_key,
                "rows": 1
            }
            
            response = self.session.get(search_url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            result = data.get("response", {}).get("docs", [{}])[0]
            
            return {
                "acquisition": result.get("acquisition", ""),
                "credit_line": result.get("credit_line", "")
            }
            
        except Exception as e:
            print(f"Error getting provenance from Smithsonian: {e}")
            return None
